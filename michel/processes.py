"""Lit /proc et note chaque processus par les règles locales. Lecture seule."""

import os
import pwd
import re
import time
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from michel import activity, origin
from michel.activity import Activity, Socket
from michel.analysis import score
from michel.i18n import N, day, t
from michel.models import Event
from michel.origin import Origin
from michel.rules import HIGH, LOW, MEDIUM, Finding, check_text

PROC = Path("/proc")
MAX_COMMAND = 20_000
_TICKS = os.sysconf("SC_CLK_TCK")
_PAGE = os.sysconf("SC_PAGE_SIZE")
_KERNEL_NAME = re.compile(r"\[?(?:kworker|ksoftirqd|kthreadd|kswapd|migration)\b")
_TEMPORARY = ("/tmp/", "/var/tmp/", "/dev/shm/")


@dataclass(frozen=True)
class Process:
    event: Event
    pid: int
    name: str
    user: str
    parent: str
    program: str  # vide si le système ne nous laisse pas le lire
    memory: int  # octets
    cpu: float  # pourcentage moyen depuis le démarrage
    activity: Activity = Activity()


def stat_fields(folder: Path) -> list[str]:
    """Champs de /proc/<pid>/stat après le nom, qui peut contenir des parenthèses."""
    return (folder / "stat").read_text(errors="replace").rsplit(")", 1)[1].split()


def check_process(command: str, program: str) -> list[Finding]:
    found = check_text(command)
    path = program.removesuffix(" (deleted)")
    if path.startswith("/memfd:"):
        found.append(
            (HIGH, N("tourne uniquement en mémoire, sans fichier sur le disque"))
        )
    elif path.startswith(_TEMPORARY):
        found.append((MEDIUM, N("exécute un programme depuis un dossier temporaire")))
    elif program != path:
        found.append((LOW, N("son fichier a été supprimé ou mis à jour depuis")))
    # Un vrai processus du noyau n'a pas de ligne de commande.
    if _KERNEL_NAME.match(command):
        found.append((HIGH, N("se fait passer pour un processus du noyau")))
    return found


def _arguments(folder: Path) -> list[str]:
    raw = (folder / "cmdline").read_bytes()[:MAX_COMMAND]
    return [a.decode(errors="replace") for a in raw.split(b"\0") if a]


def _program(folder: Path) -> str:
    try:
        return os.readlink(folder / "exe")
    except OSError:
        return ""


def _hidden(folder: Path, argv: list[str]) -> Origin:
    """Programme d'un autre utilisateur : Linux ne dit pas quel fichier tourne."""
    groups = (folder / "cgroup").read_text(errors="replace")
    if service := re.search(r"/system\.slice/(?:.*/)?([^/\n]+)\.service", groups):
        return Origin("service", service[1])
    # Il écrit lui-même sa ligne de commande : ce n'est qu'une déclaration.
    if argv[0].startswith("/"):
        claimed = origin.find([argv[0]])[argv[0]]
        if not claimed.unknown:
            return Origin("declared", str(claimed))
    return Origin("unknown", argv[0])


def _visible(folder: Path, program: str) -> Origin:
    path = program.removesuffix(" (deleted)")
    if path != program:
        # Remplacé par une mise à jour : on ne peut plus comparer l'ancien fichier.
        known = origin.find([path])[path]
        return Origin("unknown" if known.unknown else "unchecked", known.name or path)
    try:
        running, listed = (folder / "exe").stat(), os.stat(path)
        same = (running.st_dev, running.st_ino) == (listed.st_dev, listed.st_ino)
    except OSError:
        same = False
    if same:
        return origin.find([path])[path]
    # Dans un bac à sable ou un conteneur, ce chemin désigne un autre fichier.
    try:
        info = (folder / "root/.flatpak-info").read_text(errors="replace")
        if name := re.search(r"^name=(.+)$", info, re.MULTILINE):
            return Origin("flatpak", name[1])
    except OSError:
        pass
    return Origin("unknown", path)


def _script(folder: Path, argv: list[str], program: str) -> str | None:
    code = origin.script([program or argv[0], *argv[1:]])
    if not code:
        return code
    try:
        return os.path.join(os.readlink(folder / "cwd"), code)
    except OSError:
        return code


def _origin(folder: Path, argv: list[str], program: str) -> Origin:
    main = _visible(folder, program) if program else _hidden(folder, argv)
    code = _script(folder, argv, program)
    if code is None or main.kind in {"service", "flatpak"}:
        return main
    if code == "":
        return origin.worst([main, Origin("inline")])
    return origin.worst([main, origin.find([code])[code]])


def _prepare(folders: list[Path]) -> None:
    """Cherche tous les paquets en une fois : un par un, ce serait bien plus long."""
    paths = []
    for folder in folders:
        try:
            argv, program = _arguments(folder), _program(folder)
            if argv:
                paths += [program.removesuffix(" (deleted)") or argv[0]]
                paths += [_script(folder, argv, program) or ""]
        except OSError:
            continue
    origin.find([path for path in paths if path.startswith("/")])


def _read(
    folder: Path, uptime: float, sockets: dict[str, Socket], units: set[str]
) -> Process | None:
    argv = _arguments(folder)
    command = " ".join(argv)
    if not command:
        return None  # processus du noyau, ou déjà terminé
    fields = stat_fields(folder)
    name = (folder / "comm").read_text(errors="replace").strip()
    uid = folder.stat().st_uid
    program = _program(folder)
    try:
        user = pwd.getpwuid(uid).pw_name
    except KeyError:
        user = str(uid)
    try:
        parent = (folder.parent / fields[1] / "comm").read_text(errors="replace")
        parent = f"{parent.strip()} ({fields[1]})"
    except OSError:
        parent = t("inconnu")
    age = max(uptime - int(fields[19]) / _TICKS, 1)
    pid = int(folder.name)
    found = check_process(command, program)
    source = _origin(folder, argv, program)
    actions = activity.read(folder, sockets, units)
    code = _script(folder, argv, program)
    opened = code is not None and (not code or source.unknown)
    interactive = code is None and origin.interprets(program or argv[0])
    found += activity.check(actions, source.unknown, opened or interactive)
    event = score(N("processus"), command, found, 90, source=source)
    started = datetime.fromtimestamp(time.time() - age)
    event = replace(
        event,
        time=f"{day(started)} {started:%H:%M}",
        # Seuls tes propres processus peuvent être arrêtés, et pas Michel lui-même.
        pid=pid if uid == os.getuid() and pid != os.getpid() else 0,
        started=fields[19],
    )
    return Process(
        event=event,
        pid=pid,
        name=name,
        user=user,
        parent=parent,
        program=program,
        memory=int((folder / "statm").read_text().split()[1]) * _PAGE,
        cpu=100 * (int(fields[11]) + int(fields[12])) / _TICKS / age,
        activity=actions,
    )


def _folders(proc: Path) -> list[Path]:
    return [folder for folder in proc.iterdir() if folder.name.isdigit()]


def scan(proc: Path = PROC, folders: list[Path] | None = None) -> list[Process]:
    """Tous les processus, ou ceux de `folders` : les plus suspects d'abord, puis les
    plus gourmands.
    """
    uptime = float((proc / "uptime").read_text().split()[0])
    found = []
    folders = _folders(proc) if folders is None else folders
    _prepare(folders)
    sockets, units = activity.sockets(proc), activity.enabled_units()
    for folder in folders:
        try:
            process = _read(folder, uptime, sockets, units)
        except (OSError, ValueError, IndexError):
            continue  # terminé pendant la lecture
        if process:
            found.append(process)
    return sorted(found, key=lambda p: (p.event.trust, -p.cpu, -p.memory))


class Sentry:
    """Repère les processus suspects, déjà là ou nouveaux. Un signalement chacun."""

    def __init__(self) -> None:
        self._seen: set[str] = set()
        self._reported: set[tuple] = set()

    def check(self, everything: bool = False) -> list[Process]:
        """`everything` : relit aussi les anciens, dont les signes ont pu changer."""
        folders = _folders(PROC)
        new = [f for f in folders if everything or f.name not in self._seen]
        self._seen = {folder.name for folder in folders}
        found = []
        for process in scan(folders=new) if new else []:
            # Les commandes que Michel lance ont déjà eu ton accord.
            own = process.parent.endswith(f"({os.getpid()})")
            key = (process.program or process.name, process.event.reasons)
            if (
                process.event.level in {"douteux", "dangereux"}
                and not own
                and process.pid != os.getpid()
                and key not in self._reported
            ):
                self._reported.add(key)
                found.append(process)
        return found
