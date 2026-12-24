"""Processus de macOS, sans `/proc` : `ps`, `lsof`, `launchctl` et la libc.

Lecture seule. Le réseau des autres utilisateurs demande des droits administrateur.
"""

import ctypes
import ipaddress
import os
import plistlib
import re
import struct
import subprocess
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from michel import origin
from michel.activity import Activity, Socket
from michel.i18n import N, t
from michel.origin import Origin
from michel.platforms.base import Running
from michel.rules import LOW, MEDIUM, Finding

MAX_COMMAND = 20_000
_MAX_ANCESTORS = 20
_COLUMNS = "pid=,ppid=,uid=,rss=,time=,etime=,lstart=,stat="
_TEMPORARY = re.compile(r"(?:/private)?(?:/tmp|/var/tmp|/var/folders)/")
_AGENTS = ("Library/LaunchAgents", "/Library/LaunchAgents")
_CTL_KERN, _KERN_PROCARGS2 = 1, 49
_ARG_MAX = 1024 * 1024
_PATH_MAX = 4096


@dataclass(frozen=True)
class Row:
    pid: int
    parent: int
    uid: int
    memory: int  # octets
    cpu: float  # secondes
    age: float
    started: str
    zombie: bool


def _output(*command: str, timeout: int = 10) -> tuple[int, str]:
    """(numéro de l'outil lancé, ce qu'il a écrit)."""
    process = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        # UTC : l'heure de départ d'un processus ne doit pas changer avec la saison.
        env={"LC_ALL": "C", "TZ": "UTC", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
    )
    try:
        data, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        process.kill()
        process.communicate()
        raise OSError(t("{tool} ne répond pas", tool=command[0])) from error
    return process.pid, data.decode(errors="replace")


# Lecture des réponses


def seconds(text: str) -> float:
    """« 2-03:04:05 », « 03:04:05 » ou « 4:05.67 »."""
    days, _, rest = text.rpartition("-")
    total = 0.0
    for part in rest.replace(",", ".").split(":"):
        total = total * 60 + float(part)
    return total + 86_400 * int(days or 0)


def rows(text: str) -> dict[int, Row]:
    found = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 12:  # la date de départ compte pour cinq
            continue
        try:
            row = Row(
                pid=int(fields[0]),
                parent=int(fields[1]),
                uid=int(fields[2]),
                memory=int(fields[3]) * 1024,
                cpu=seconds(fields[4]),
                age=max(seconds(fields[5]), 1),
                started=" ".join(fields[6:11]),
                zombie=fields[11].startswith("Z"),
            )
        except ValueError:
            continue
        found[row.pid] = row
    return found


def arguments(data: bytes) -> list[str]:
    """Réponse de KERN_PROCARGS2 : nombre, programme, zéros, puis les arguments.

    Les variables d'environnement suivent : elles ne sont jamais lues.
    """
    if len(data) < 4:
        return []
    [count] = struct.unpack_from("=i", data)
    _, _, rest = data[4:].partition(b"\0")
    parts = rest.lstrip(b"\0").split(b"\0", max(count, 0))[: max(count, 0)]
    kept, size = [], 0
    for part in parts:
        size += len(part)
        if size > MAX_COMMAND:
            break
        if part:
            kept.append(part.decode(errors="replace"))
    return kept


def commands(text: str, asked: Iterable[int]) -> dict[int, list[str]]:
    """Réponse de `ps` pour les processus dont la libc ne dit rien."""
    asked, found, twice = set(asked), {}, set()
    for line in text.splitlines():
        number, _, command = line.strip().partition(" ")
        if not number.isdigit() or int(number) not in asked:
            continue
        if int(number) in found:
            twice.add(int(number))  # un retour à la ligne imite un autre processus
        found[int(number)] = command[:MAX_COMMAND].split()
    return {pid: argv for pid, argv in found.items() if pid not in twice}


def _socket(name: str, listening: bool) -> Socket | None:
    host, _, port = name.rpartition(":")
    host = host.strip("[]")
    try:
        address = ipaddress.ip_address("0.0.0.0" if host == "*" else host)
        address = getattr(address, "ipv4_mapped", None) or address
        return Socket(listening, str(address), int(port))
    except ValueError:
        return None


def sockets(text: str) -> dict[int, tuple[Socket, ...]]:
    """Réponse de `lsof -F pnT` : un champ par ligne, le numéro du processus d'abord."""
    found: dict[int, set[Socket]] = {}
    pid, name, state = 0, "", ""

    def keep() -> None:
        if name and state in {"LISTEN", "ESTABLISHED"}:
            listening = state == "LISTEN"
            side = name if listening else name.partition("->")[2]
            if socket := _socket(side, listening):
                found.setdefault(pid, set()).add(socket)

    for line in text.splitlines():
        kind, value = line[:1], line[1:]
        if kind in {"p", "f"}:
            keep()
            name = state = ""
        if kind == "p" and value.isdigit():
            pid = int(value)
        elif kind == "n":
            name = value
        elif kind == "T" and value.startswith("ST="):
            state = value[3:]
    keep()
    return {
        pid: tuple(sorted(items, key=lambda s: (not s.listening, s.address, s.port)))
        for pid, items in found.items()
    }


def labels(text: str) -> dict[int, str]:
    """Réponse de `launchctl list` : numéro, code de sortie, nom du service."""
    found = {}
    for line in text.splitlines():
        fields = line.split("\t")
        if len(fields) == 3 and fields[0].isdigit():
            found[int(fields[0])] = fields[2]
    return found


# Ce que fait un processus


def agents(folders: Iterable[Path] | None = None) -> set[str]:
    """Services ajoutés à ta session. Ceux de macOS ne sont pas cités."""
    if folders is None:
        folders = [Path.home() / folder for folder in _AGENTS]
    found = set()
    for folder in folders:
        for path in folder.glob("*.plist"):
            try:
                found.add(plistlib.loads(path.read_bytes())["Label"])
            except Exception:  # contenu libre : `plistlib` échoue de bien des façons
                found.add(path.stem)
    return {name for name in found if isinstance(name, str)}


def signs(program: str) -> list[Finding]:
    # macOS déplace lui-même là une app téléchargée, pour l'isoler.
    if _TEMPORARY.match(program) and "/AppTranslocation/" not in program:
        return [(MEDIUM, N("exécute un programme depuis un dossier temporaire"))]
    if program and not os.path.exists(program):
        return [(LOW, N("son fichier a été supprimé ou mis à jour depuis"))]
    return []


# Appels à la libc

_libc: ctypes.CDLL | None = None


def _system() -> ctypes.CDLL:
    global _libc
    if _libc is None:
        _libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    return _libc


def _program(pid: int) -> str:
    buffer = ctypes.create_string_buffer(_PATH_MAX)
    size = _system().proc_pidpath(pid, buffer, ctypes.c_uint32(_PATH_MAX))
    return os.fsdecode(buffer.raw[:size]) if size > 0 else ""


def _arguments(pid: int) -> list[str]:
    """Vide si le processus n'est pas à toi."""
    name = (ctypes.c_int * 3)(_CTL_KERN, _KERN_PROCARGS2, pid)
    buffer = ctypes.create_string_buffer(_ARG_MAX)
    size = ctypes.c_size_t(_ARG_MAX)
    failed = _system().sysctl(
        name, ctypes.c_uint(3), buffer, ctypes.byref(size), None, ctypes.c_size_t(0)
    )
    return [] if failed else arguments(memoryview(buffer)[: size.value].tobytes())


# Le programme et son origine


def _code(argv: list[str], program: str) -> str | None:
    return origin.script([program or argv[0], *argv[1:]])


def _source(row: Row, argv: list[str], exact: bool, program: str) -> Origin:
    code = _code(argv, program)
    if program:
        main = origin.find([program])[program]
        try:
            changed = os.stat(program).st_ctime > time.time() - row.age - 1
        except OSError:
            changed = True
        if changed:  # le fichier d'aujourd'hui n'est pas forcément celui qui tourne
            main = Origin("unknown", program)
    else:
        main = Origin("unknown", argv[0])
    if code is None:
        return main
    if code == "":
        return origin.worst([main, Origin("inline")])
    # Un chemin relatif ou mal découpé pourrait désigner un autre fichier.
    if not exact or not code.startswith("/"):
        return origin.worst([main, Origin("unknown", code)])
    return origin.worst([main, origin.find([code])[code]])


def _user(uid: int) -> str:
    import pwd  # absent de Windows, où les tests chargent aussi ce fichier

    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def _ancestors(row: Row, table: dict[int, Row]) -> tuple[str, ...]:
    names: list[str] = []
    while (parent := table.get(row.parent)) and len(names) < _MAX_ANCESTORS:
        names.append(os.path.basename(_program(parent.pid)) or str(parent.pid))
        row = parent
    return tuple(names)


def _table() -> dict[int, Row]:
    tool, text = _output("/bin/ps", "-axww", "-o", _COLUMNS)
    found = rows(text)
    found.pop(tool, None)  # `ps` se voit lui-même
    return found


def pids() -> set[int]:
    return {pid for pid, row in _table().items() if pid > 0 and not row.zombie}


def _network(mine: list[int]) -> dict[int, tuple[Socket, ...]] | None:
    if not mine:
        return {}
    # « -a » : ces processus ET ces connexions, au lieu de l'un ou l'autre.
    options = ("-nP", "-a", "-iTCP", "-sTCP:LISTEN,ESTABLISHED", "-F", "pnT")
    numbers = ",".join(map(str, mine))
    try:
        return sockets(_output("/usr/sbin/lsof", *options, "-p", numbers)[1])
    except OSError:
        return None


def _services() -> dict[int, str]:
    try:
        found = labels(_output("/bin/launchctl", "list")[1])
    except OSError:
        return {}
    known = agents()
    return {pid: name for pid, name in found.items() if name in known}


def processes(only: Iterable[int] | None = None) -> list[Running]:
    table = _table()
    asked = table if only is None else set(only)
    kept = [
        row for row in table.values() if row.pid in asked and row.pid and not row.zombie
    ]
    programs = {row.pid: _program(row.pid) for row in kept}
    argvs = {row.pid: _arguments(row.pid) for row in kept}
    exact = {pid for pid, argv in argvs.items() if argv}
    if hidden := [str(pid) for pid in argvs if pid not in exact]:
        listed = _output("/bin/ps", "-ww", "-o", "pid=,args=", "-p", ",".join(hidden))
        argvs |= commands(listed[1], map(int, hidden))
    # Tous à la fois : les signatures sont vérifiées en parallèle.
    codes = [_code(argvs[pid], programs[pid]) or "" for pid in exact if argvs.get(pid)]
    origin.find([p for p in (*programs.values(), *codes) if p.startswith("/")])
    network = _network([row.pid for row in kept if row.uid == os.getuid()])
    services = _services()
    found = []
    for row in kept:
        program = programs[row.pid]
        argv = argvs[row.pid] or ([program] if program else [])
        if not argv:
            continue  # terminé pendant la lecture
        mine = row.uid == os.getuid()
        names = _ancestors(row, table)
        service = services.get(row.pid, "")
        found.append(
            Running(
                pid=row.pid,
                name=os.path.basename(program or argv[0]),
                user=_user(row.uid),
                parent=f"{names[0]} ({row.parent})" if names else t("inconnu"),
                argv=tuple(argv),
                program=program,
                memory=row.memory,
                cpu=100 * row.cpu / row.age,
                age=row.age,
                started=row.started,
                mine=mine,
                origin=_source(row, argv, row.pid in exact, program),
                script=_code(argv, program),
                activity=Activity(
                    network.get(row.pid, ()) if mine and network is not None else None,
                    t("à l'ouverture de session ({name})", name=service)
                    if service
                    else "",
                    names,
                ),
            )
        )
    return found


def _one(pid: int) -> Row | None:
    return rows(_output("/bin/ps", "-o", _COLUMNS, "-p", str(pid))[1]).get(pid)


def still_running(pid: int, started: str) -> bool:
    try:
        row = _one(pid)
    except OSError:
        return False
    return row is not None and row.started == started and not row.zombie


def own_use() -> tuple[int, float, float]:
    if not (row := _one(os.getpid())):
        raise OSError(t("inconnu"))
    return row.memory, row.cpu, row.age
