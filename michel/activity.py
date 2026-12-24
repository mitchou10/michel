"""Ce que fait un processus : réseau, démarrage automatique, programme qui l'a lancé.

Lit /proc, sans rien exécuter ni envoyer.
"""

import ipaddress
import os
from dataclasses import dataclass
from pathlib import Path

from michel.i18n import N, t
from michel.rules import LOW, MEDIUM, Finding

_LISTEN, _CONNECTED = "0A", "01"
_READERS = {
    "soffice.bin", "evince", "papers", "okular", "atril", "xreader", "thunderbird",
}  # fmt: skip
_UNITS = ("/etc/systemd/user", "/usr/lib/systemd/user")
_MAX_ANCESTORS = 20


@dataclass(frozen=True)
class Socket:
    listening: bool
    address: str  # à l'écoute : la sienne ; connecté : celle d'en face
    port: int

    @property
    def local(self) -> bool:
        """Ne sort pas de cette machine."""
        return ipaddress.ip_address(self.address).is_loopback

    def __str__(self) -> str:
        host = f"[{self.address}]" if ":" in self.address else self.address
        return f"{host}:{self.port}"


@dataclass(frozen=True)
class Activity:
    sockets: tuple[Socket, ...] | None = None  # None : Linux ne nous laisse pas lire
    autostart: str = ""  # ce qui le lance tout seul
    ancestors: tuple[str, ...] = ()  # du plus proche au plus lointain

    @property
    def listens(self) -> list[Socket]:
        return [s for s in self.sockets or () if s.listening]

    @property
    def remotes(self) -> list[Socket]:
        return [s for s in self.sockets or () if not s.listening and not s.local]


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
            lines = (proc / "net" / name).read_text().splitlines()[1:]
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
            stat = (current / "stat").read_text(errors="replace")
            current = folder.parent / stat.rsplit(")", 1)[1].split()[1]
            names.append((current / "comm").read_text(errors="replace").strip())
        except (OSError, IndexError):
            break
    return tuple(names)


def _autostart(folder: Path, units: set[str], ancestors: tuple[str, ...]) -> str:
    if "cron" in ancestors:
        return t("tâche planifiée (cron)")
    try:
        group = (folder / "cgroup").read_text(errors="replace").strip()
    except OSError:
        return ""
    unit = group.rpartition("/")[2].replace(r"\x2d", "-")
    if unit.endswith("@autostart.service"):
        name = unit.removeprefix("app-").removesuffix("@autostart.service")
        return t("à l'ouverture de session ({name})", name=name)
    if "/user@" in group and unit in units:
        return t("à l'ouverture de session ({name})", name=unit)
    return ""


def read(folder: Path, known: dict[str, Socket], units: set[str]) -> Activity:
    ancestors = _ancestors(folder)
    return Activity(
        _opened(folder, known), _autostart(folder, units, ancestors), ancestors
    )


def check(activity: Activity, unknown: bool, opened_code: bool) -> list[Finding]:
    """`unknown` : programme d'origine inconnue. `opened_code` : interpréteur lancé
    sans script venu d'un paquet.

    Le réseau et le démarrage automatique sont banals : ils ne comptent que si l'on ne
    sait pas d'où vient le programme.
    """
    found = []
    if opened_code and activity.ancestors and activity.ancestors[0] in _READERS:
        found.append((MEDIUM, N("lancé par un lecteur de documents ou de courrier")))
    if unknown:
        if any(not socket.local for socket in activity.listens):
            found.append((MEDIUM, N("accepte des connexions venues du réseau")))
        if activity.remotes:
            found.append((LOW, N("connecté à une autre machine")))
        if activity.autostart:
            found.append((LOW, N("se lance tout seul")))
    return found


def _several(items: list[Socket]) -> str:
    shown = ", ".join(str(item) for item in items[:5])
    if len(items) > 5:
        shown += " " + t("et {n} autres", n=len(items) - 5)
    return shown


def details(activity: Activity) -> list[tuple[str, str]]:
    rows = []
    if activity.autostart:
        rows.append((t("Se lance tout seul"), activity.autostart))
    if activity.sockets is None:
        rows.append((t("Réseau"), t("illisible sans droits administrateur")))
        return rows
    opened = [socket for socket in activity.listens if not socket.local]
    private = [socket for socket in activity.listens if socket.local]
    for title, items in (
        (t("Attend des connexions du réseau"), opened),
        (t("Attend des connexions de cette machine"), private),
        (t("Connecté à"), activity.remotes),
    ):
        if items:
            rows.append((title, _several(items)))
    if not activity.listens and not activity.remotes:
        rows.append((t("Réseau"), t("aucune connexion TCP")))
    return rows
