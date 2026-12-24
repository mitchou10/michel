"""Lit /proc : processus, connexions, services. Rien n'est exécuté ni envoyé."""

import ipaddress
import os
import pwd
import re
from collections.abc import Iterable
from pathlib import Path

from michel import origin
from michel.activity import Activity, Socket
from michel.i18n import N, t
from michel.origin import Origin
from michel.platforms.base import Running
from michel.rules import HIGH, LOW, MEDIUM, Finding

PROC = Path("/proc")
MAX_COMMAND = 20_000
_TICKS = os.sysconf("SC_CLK_TCK")
_PAGE = os.sysconf("SC_PAGE_SIZE")
_KERNEL_NAME = re.compile(r"\[?(?:kworker|ksoftirqd|kthreadd|kswapd|migration)\b")
_TEMPORARY = ("/tmp/", "/var/tmp/", "/dev/shm/")
_LISTEN, _CONNECTED = "0A", "01"
_UNITS = ("/etc/systemd/user", "/usr/lib/systemd/user")
_MAX_ANCESTORS = 20


def stat_fields(folder: Path) -> list[str]:
    """Champs de /proc/<pid>/stat après le nom, qui peut contenir des parenthèses."""
    return (
        (folder / "stat")
        .read_text(errors="replace", encoding="utf-8")
        .rsplit(")", 1)[1]
        .split()
    )


def signs(command: str, program: str) -> list[Finding]:
    """Signes propres à Linux, dans la commande ou le chemin du programme."""
    found = []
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


# Ce que fait un processus


def _address(text: str) -> tuple[str, int]:
    """« 0100007F:1F90 » : adresse par mots de 4 octets à l'envers, puis port."""
    host, _, port = text.partition(":")
    raw = bytes.fromhex(host)
    raw = b"".join(raw[i : i + 4][::-1] for i in range(0, len(raw), 4))
    address = ipaddress.ip_address(raw)
    # Une adresse IPv4 vue à travers une prise IPv6.
    return str(getattr(address, "ipv4_mapped", None) or address), int(port, 16)


def sockets(proc: Path) -> dict[str, Socket]:
    """Prises TCP utiles, par numéro d'inode."""
    found = {}
    for name in ("tcp", "tcp6"):
        try:
            lines = (proc / "net" / name).read_text(encoding="utf-8").splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            fields = line.split()
            if len(fields) > 9 and fields[3] in {_LISTEN, _CONNECTED}:
                listening = fields[3] == _LISTEN
                address, port = _address(fields[1 if listening else 2])
                found[fields[9]] = Socket(listening, address, port)
    return found


def _opened(folder: Path, known: dict[str, Socket]) -> tuple[Socket, ...] | None:
    try:
        entries = list((folder / "fd").iterdir())
    except OSError:
        return None
    found = set()
    for entry in entries:
        try:
            target = os.readlink(entry)
        except OSError:
            continue  # refermé entre-temps
        if target.startswith("socket:[") and target[8:-1] in known:
            found.add(known[target[8:-1]])
    return tuple(sorted(found, key=lambda s: (not s.listening, s.address, s.port)))


def enabled_units(home: Path | None = None) -> set[str]:
    """Services que ta session lance d'elle-même."""
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    own = home or config / "systemd/user"
    return {
        unit.name
        for folder in (own, *map(Path, _UNITS))
        for unit in folder.glob("*.wants/*.service")
    }


def _ancestors(folder: Path) -> tuple[str, ...]:
    names, current = [], folder
    while len(names) < _MAX_ANCESTORS:
        try:
            stat = (current / "stat").read_text(errors="replace", encoding="utf-8")
            current = folder.parent / stat.rsplit(")", 1)[1].split()[1]
            names.append(
                (current / "comm").read_text(errors="replace", encoding="utf-8").strip()
            )
        except (OSError, IndexError):
            break
    return tuple(names)


def _autostart(folder: Path, units: set[str], ancestors: tuple[str, ...]) -> str:
    if "cron" in ancestors:
        return t("tâche planifiée (cron)")
    try:
        group = (
            (folder / "cgroup").read_text(errors="replace", encoding="utf-8").strip()
        )
    except OSError:
        return ""
    unit = group.rpartition("/")[2].replace(r"\x2d", "-")
    if unit.endswith("@autostart.service"):
        name = unit.removeprefix("app-").removesuffix("@autostart.service")
        return t("à l'ouverture de session ({name})", name=name)
    if "/user@" in group and unit in units:
        return t("à l'ouverture de session ({name})", name=unit)
    return ""


def read_activity(folder: Path, known: dict[str, Socket], units: set[str]) -> Activity:
    ancestors = _ancestors(folder)
    return Activity(
        _opened(folder, known), _autostart(folder, units, ancestors), ancestors
    )


# Le programme et son origine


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
    groups = (folder / "cgroup").read_text(errors="replace", encoding="utf-8")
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
        info = (folder / "root/.flatpak-info").read_text(
            errors="replace", encoding="utf-8"
        )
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
) -> Running | None:
    argv = _arguments(folder)
    if not " ".join(argv):
        return None  # processus du noyau, ou déjà terminé
    fields = stat_fields(folder)
    name = (folder / "comm").read_text(errors="replace", encoding="utf-8").strip()
    uid = folder.stat().st_uid
    program = _program(folder)
    try:
        user = pwd.getpwuid(uid).pw_name
    except KeyError:
        user = str(uid)
    try:
        parent = (folder.parent / fields[1] / "comm").read_text(
            errors="replace", encoding="utf-8"
        )
        parent = f"{parent.strip()} ({fields[1]})"
    except OSError:
        parent = t("inconnu")
    age = max(uptime - int(fields[19]) / _TICKS, 1)
    return Running(
        pid=int(folder.name),
        name=name,
        user=user,
        parent=parent,
        argv=tuple(argv),
        program=program,
        memory=int((folder / "statm").read_text(encoding="utf-8").split()[1]) * _PAGE,
        cpu=100 * (int(fields[11]) + int(fields[12])) / _TICKS / age,
        age=age,
        started=fields[19],
        mine=uid == os.getuid(),
        origin=_origin(folder, argv, program),
        script=_script(folder, argv, program),
        activity=read_activity(folder, sockets, units),
    )


def pids(proc: Path = PROC) -> set[int]:
    return {int(folder.name) for folder in proc.iterdir() if folder.name.isdigit()}


def processes(only: Iterable[int] | None = None, proc: Path = PROC) -> list[Running]:
    uptime = float((proc / "uptime").read_text(encoding="utf-8").split()[0])
    folders = [proc / str(pid) for pid in (pids(proc) if only is None else only)]
    _prepare(folders)
    known, units = sockets(proc), enabled_units()
    found = []
    for folder in folders:
        try:
            running = _read(folder, uptime, known, units)
        except (OSError, ValueError, IndexError):
            continue  # terminé pendant la lecture
        if running:
            found.append(running)
    return found


def still_running(pid: int, started: str) -> bool:
    try:
        fields = stat_fields(PROC / str(pid))
        # Z : terminé, en attente d'être ramassé par son parent.
        return fields[19] == started and fields[0] != "Z"
    except (OSError, IndexError):
        return False


def own_use(proc: Path = PROC) -> tuple[int, float, float]:
    fields = stat_fields(proc / "self")
    uptime = float((proc / "uptime").read_text(encoding="utf-8").split()[0])
    seconds = max(uptime - int(fields[19]) / _TICKS, 0.01)
    # Pss : la mémoire partagée avec d'autres programmes est comptée en proportion.
    lines = (proc / "self" / "smaps_rollup").read_text(encoding="utf-8").splitlines()
    memory = next(int(line.split()[1]) for line in lines if line.startswith("Pss:"))
    cpu = (int(fields[11]) + int(fields[12])) / _TICKS
    return memory * 1024, cpu, seconds
