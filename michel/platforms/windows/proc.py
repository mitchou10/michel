"""Processus de Windows, par son API. Lecture seule, sans droits administrateur.

Windows ne dit presque rien des processus des autres utilisateurs : ce qui manque reste
inconnu.
"""

import ctypes
import ipaddress
import ntpath
import os
import struct
import time
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache

from michel import origin
from michel.activity import Activity, Socket
from michel.i18n import N, t
from michel.origin import Origin
from michel.platforms.base import Running
from michel.platforms.windows import startup
from michel.platforms.windows.api import NUMBER, Handle, failure, library
from michel.rules import LOW, Finding

MAX_COMMAND = 20_000
_MAX_ANCESTORS = 20
_QUERY, _TERMINATE, _WAIT = 0x1000, 0x0001, 0x0010_0000
_STILL_THERE = 0x102  # réponse de WaitForSingleObject : pas encore terminé
_COMMAND_LINE = 60
_TOKEN_USER = 1
_LISTENING, _CONNECTED = 2, 5
_VALUED = (
    "configurationname",
    "executionpolicy",
    "inputformat",
    "outputformat",
    "psconsolefile",
    "version",
    "windowstyle",
    "workingdirectory",
)
_EPOCH = 11_644_473_600  # secondes entre 1601, début du temps de Windows, et 1970


class _Entry(ctypes.Structure):
    _fields_ = [
        ("size", NUMBER),
        ("usage", NUMBER),
        ("pid", NUMBER),
        ("heap", ctypes.c_void_p),
        ("module", NUMBER),
        ("threads", NUMBER),
        ("parent", NUMBER),
        ("priority", ctypes.c_int32),
        ("flags", NUMBER),
        ("name", ctypes.c_wchar * 260),
    ]


class _Memory(ctypes.Structure):
    _fields_ = [
        ("size", NUMBER),
        ("faults", NUMBER),
        ("peak", ctypes.c_size_t),
        ("used", ctypes.c_size_t),
        ("others", ctypes.c_size_t * 6),
    ]


@dataclass(frozen=True)
class Details:
    """Ce que Windows veut bien dire d'un processus."""

    program: str = ""
    argv: tuple[str, ...] = ()
    sid: bytes = b""
    created: int = 0  # en dixièmes de microseconde, depuis 1601
    cpu: float = 0.0
    memory: int = 0

    @property
    def age(self) -> float:
        started = self.created / 1e7 - _EPOCH
        return max(time.time() - started, 1) if self.created else 1


# Lecture des réponses


def _table(data: bytes, layout: str, take: tuple[int, ...]) -> Iterable[list]:
    [count] = struct.unpack_from("<I", data) if len(data) >= 4 else [0]
    size = struct.calcsize(layout)
    for index in range(min(count, (len(data) - 4) // size)):
        row = struct.unpack_from(layout, data, 4 + index * size)
        yield [row[i] for i in take]


def sockets(four: bytes, six: bytes) -> dict[int, tuple[Socket, ...]]:
    """Tables de connexions de Windows, en IPv4 puis en IPv6."""
    found: dict[int, set[Socket]] = {}
    # état, adresse, port, adresse d'en face, port d'en face, processus
    tables = (
        _table(four, "<I4s4s4s4sI", (0, 1, 2, 3, 4, 5)),
        _table(six, "<16sI4s16sI4sII", (6, 0, 2, 3, 5, 7)),
    )
    for table in tables:
        for state, here, port, there, other, pid in table:
            if state not in {_LISTENING, _CONNECTED}:
                continue
            listening = state == _LISTENING
            address = ipaddress.ip_address(here if listening else there)
            address = getattr(address, "ipv4_mapped", None) or address
            [number] = struct.unpack(">H", (port if listening else other)[:2])
            found.setdefault(pid, set()).add(Socket(listening, str(address), number))
    return {
        pid: tuple(sorted(items, key=lambda s: (not s.listening, s.address, s.port)))
        for pid, items in found.items()
    }


def _powershell(options: list[str]) -> str | None:
    """PowerShell accepte les débuts de mots : « -f » pour « -File »."""
    rest = iter(options)
    for option in rest:
        word = option[1:].casefold()
        if option[:1] not in {"-", "/"}:
            return ""  # le reste est une commande
        if word and "file".startswith(word):
            return next(rest, None)
        if word == "ec" or word and word in {"command"[:n] for n in range(1, 8)}:
            return ""
        if word and "encodedcommand".startswith(word):
            return ""
        if word == "ep" or word and any(full.startswith(word) for full in _VALUED):
            next(rest, None)
    return None


def code(argv: list[str]) -> str | None:
    """Comme `origin.script`, avec les options propres à Windows."""
    if not argv:
        return None
    name = ntpath.basename(argv[0]).casefold().removesuffix(".exe")
    options = argv[1:]
    if name in {"powershell", "pwsh"}:
        return _powershell(options)
    if name == "cmd":
        return "" if any(o[:2].casefold() in {"/c", "/k"} for o in options) else None
    if name in {"wscript", "cscript", "mshta"}:
        return next((o for o in options if not o.startswith("//")), None)
    if name in {"rundll32", "regsvr32", "msiexec"}:
        return "" if options else None
    return origin.script([name, *options])


def signs(program: str) -> list[Finding]:
    if program and not os.path.exists(program):
        return [(LOW, N("son fichier a été supprimé ou mis à jour depuis"))]
    return []


def text(data: bytes) -> str:
    """Texte rangé par Windows : sa longueur, son adresse, puis ses lettres."""
    start = ctypes.sizeof(ctypes.c_void_p) * 2
    length = int.from_bytes(data[:2], "little")
    found = data[start : start + length].decode("utf-16-le", errors="replace")
    return found[:MAX_COMMAND]


# Appels à Windows


def _listed() -> dict[int, tuple[int, str]]:
    """Numéro -> (parent, nom), pour tous les processus."""
    kernel, entry, found = library("kernel32"), _Entry(), {}
    entry.size = ctypes.sizeof(entry)
    with Handle(kernel.CreateToolhelp32Snapshot(2, 0)) as snapshot:
        more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            found[entry.pid] = (entry.parent, entry.name)
            more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
    # 0 et 4 : Windows lui-même.
    return {pid: row for pid, row in found.items() if pid > 4}


def _times(handle) -> tuple[int, float]:
    """(départ, secondes de processeur)."""
    created, ended, system, user = (ctypes.c_uint64() for _ in range(4))
    pointers = (ctypes.byref(x) for x in (created, ended, system, user))
    if not library("kernel32").GetProcessTimes(handle, *pointers):
        raise failure()
    return created.value, (system.value + user.value) / 1e7


def _program(handle) -> str:
    path, size = ctypes.create_unicode_buffer(32_768), NUMBER(32_768)
    done = library("kernel32").QueryFullProcessImageNameW(
        handle, 0, path, ctypes.byref(size)
    )
    return path.value if done else ""


def _arguments(handle) -> tuple[str, ...]:
    query, size = library("ntdll").NtQueryInformationProcess, NUMBER()
    query(handle, _COMMAND_LINE, None, 0, ctypes.byref(size))
    if not 16 <= size.value <= 1_000_000:
        return ()
    data = ctypes.create_string_buffer(size.value)
    if query(handle, _COMMAND_LINE, data, size, ctypes.byref(size)):
        return ()
    return split(text(data.raw))


def split(line: str) -> tuple[str, ...]:
    if not line.strip():
        return ()  # Windows répondrait par le nom de Michel
    count = ctypes.c_int()
    found = library("shell32").CommandLineToArgvW(line, ctypes.byref(count))
    if not found:
        return ()
    try:
        return tuple((ctypes.c_wchar_p * count.value).from_address(found))
    finally:
        library("kernel32").LocalFree(found)


def _sid(handle) -> bytes:
    """Le propriétaire, sous la forme que Windows utilise."""
    security, token = library("advapi32"), ctypes.c_void_p()
    if not security.OpenProcessToken(handle, 8, ctypes.byref(token)):
        return b""
    with Handle(token.value) as opened:
        size = NUMBER()
        security.GetTokenInformation(opened, _TOKEN_USER, None, 0, ctypes.byref(size))
        data = ctypes.create_string_buffer(size.value or 1)
        if not security.GetTokenInformation(
            opened, _TOKEN_USER, data, size, ctypes.byref(size)
        ):
            return b""
        address = ctypes.c_void_p.from_buffer(data).value
        if not address:
            return b""
        return ctypes.string_at(address, security.GetLengthSid(address))


@cache
def _user(sid: bytes) -> str:
    if not sid:
        return t("inconnu")
    name, domain = (ctypes.create_unicode_buffer(256) for _ in range(2))
    sizes, kind = (NUMBER(256), NUMBER(256)), NUMBER()
    done = library("advapi32").LookupAccountSidW(
        None,
        sid,
        name,
        ctypes.byref(sizes[0]),
        domain,
        ctypes.byref(sizes[1]),
        ctypes.byref(kind),
    )
    return name.value if done and name.value else t("inconnu")


def _details(handle) -> Details:
    created, cpu = _times(handle)
    memory = _Memory()
    memory.size = ctypes.sizeof(memory)
    library("kernel32").K32GetProcessMemoryInfo(
        handle, ctypes.byref(memory), memory.size
    )
    return Details(
        program=_program(handle),
        argv=_arguments(handle),
        sid=_sid(handle),
        created=created,
        cpu=cpu,
        memory=memory.used,
    )


def _open(pid: int, rights: int = _QUERY) -> Handle:
    return Handle(library("kernel32").OpenProcess(rights, 0, pid))


def _look(pid: int) -> Details:
    try:
        with _open(pid) as handle:
            return _details(handle)
    except OSError:
        return Details()  # protégé, ou terminé pendant la lecture


def _connections(family: int) -> bytes:
    ask, size = library("iphlpapi").GetExtendedTcpTable, NUMBER(0)
    data = ctypes.create_string_buffer(4)
    for _ in range(5):  # la table peut grandir entre deux demandes
        failed = ask(data, ctypes.byref(size), 0, family, 5, 0)
        if not failed:
            return data.raw
        if failed != 122:
            raise failure(failed)
        data = ctypes.create_string_buffer(size.value)
    return b""


def _network() -> dict[int, tuple[Socket, ...]] | None:
    try:
        return sockets(_connections(2), _connections(23))
    except OSError:
        return None


# Le programme et son origine


def _source(found: Details, name: str, script: str | None) -> Origin:
    if not found.program:
        return Origin("unknown", name)
    main = origin.find([found.program])[found.program]
    try:
        info = os.stat(found.program)
        started = found.created / 1e7 - _EPOCH
        # Un programme ouvert peut être renommé, puis remplacé par un autre.
        changed = max(info.st_mtime, info.st_ctime) > started
    except OSError:
        changed = True
    if changed:
        main = Origin("unknown", found.program)
    if not found.argv:  # sans sa ligne de commande, il peut lancer n'importe quoi
        return origin.worst([main, Origin("unknown", name)])
    if script is None:
        return main
    if script == "":
        return origin.worst([main, Origin("inline")])
    if not ntpath.isabs(script) or not ntpath.splitdrive(script)[0]:
        return origin.worst([main, Origin("unknown", script)])
    return origin.worst([main, origin.find([script])[script]])


def _ancestors(pid: int, table: dict, created: dict[int, int]) -> tuple[str, ...]:
    names: list[str] = []
    while len(names) < _MAX_ANCESTORS:
        parent = table[pid][0]
        # Windows redonne vite les numéros : un parent est toujours plus ancien.
        if parent not in table or created.get(parent, 0) > created.get(pid, 0):
            break
        names.append(table[parent][1])
        pid = parent
    return tuple(names)


def pids() -> set[int]:
    return set(_listed())


def processes(only: Iterable[int] | None = None) -> list[Running]:
    table = _listed()
    asked = set(table) if only is None else set(only) & set(table)
    # Tous, même pour n'en montrer qu'un : il faut l'âge de ses parents.
    seen = {pid: _look(pid) for pid in table}
    created = {pid: details.created for pid, details in seen.items()}
    me = seen[os.getpid()].sid if os.getpid() in seen else b""
    codes = {pid: code(list(seen[pid].argv)) for pid in asked}
    # Tous à la fois : PowerShell ne s'ouvre qu'une fois.
    origin.find([p for pid in asked for p in (seen[pid].program, codes[pid]) if p])
    network, starters = _network(), startup.programs()
    found = []
    for pid in asked:
        details, (parent, name) = seen[pid], table[pid]
        mine = bool(me) and details.sid == me
        names = _ancestors(pid, table, created)
        entry = starters.get(details.program.casefold(), "")
        found.append(
            Running(
                pid=pid,
                name=name,
                user=_user(details.sid),
                parent=f"{names[0]} ({parent})" if names else t("inconnu"),
                argv=details.argv or (details.program or name,),
                program=details.program,
                memory=details.memory,
                cpu=100 * details.cpu / details.age,
                age=details.age,
                started=str(details.created),
                mine=mine,
                origin=_source(details, name, codes[pid]),
                script=codes[pid],
                activity=Activity(
                    network.get(pid, ()) if network is not None else None,
                    t("à l'ouverture de session ({name})", name=entry) if entry else "",
                    names,
                ),
            )
        )
    return found


def _is(handle, started: str) -> bool:
    waiting = library("kernel32").WaitForSingleObject(handle, 0) == _STILL_THERE
    return waiting and str(_times(handle)[0]) == started


def still_running(pid: int, started: str) -> bool:
    try:
        with _open(pid, _QUERY | _WAIT) as handle:
            return _is(handle, started)
    except OSError:
        return False


def stop(pid: int) -> None:
    with _open(pid, _TERMINATE) as handle:
        if not library("kernel32").TerminateProcess(handle, 1):
            raise failure()


def own_use() -> tuple[int, float, float]:
    found = _look(os.getpid())
    if not found.created:
        raise OSError(t("inconnu"))
    return found.memory, found.cpu, found.age
