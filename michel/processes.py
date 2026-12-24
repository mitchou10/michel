"""Lit /proc et note chaque processus par les règles locales. Lecture seule."""

import os
import pwd
import re
import time
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from michel.analysis import score
from michel.i18n import N, day, t
from michel.models import Event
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


def _read(folder: Path, uptime: float) -> Process | None:
    raw = (folder / "cmdline").read_bytes()[:MAX_COMMAND]
    command = " ".join(a.decode(errors="replace") for a in raw.split(b"\0") if a)
    if not command:
        return None  # processus du noyau, ou déjà terminé
    fields = stat_fields(folder)
    name = (folder / "comm").read_text(errors="replace").strip()
    uid = folder.stat().st_uid
    try:
        program = os.readlink(folder / "exe")
    except OSError:
        program = ""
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
    event = score(N("processus"), command, check_process(command, program), 90)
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
    )


def scan(proc: Path = PROC) -> list[Process]:
    """Tous les processus, les plus suspects d'abord, puis les plus gourmands."""
    uptime = float((proc / "uptime").read_text().split()[0])
    found = []
    for folder in proc.iterdir():
        if folder.name.isdigit():
            try:
                process = _read(folder, uptime)
            except (OSError, ValueError, IndexError):
                continue  # terminé pendant la lecture
            if process:
                found.append(process)
    return sorted(found, key=lambda p: (p.event.trust, -p.cpu, -p.memory))
