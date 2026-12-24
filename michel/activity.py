"""Ce que fait un processus : réseau, démarrage automatique, programme qui l'a lancé.

Chaque système le lit à sa façon : voir `platforms`.
"""

import ipaddress
from dataclasses import dataclass

from michel.i18n import N, t
from michel.rules import LOW, MEDIUM, Finding

_READERS = {
    "soffice.bin", "evince", "papers", "okular", "atril", "xreader", "thunderbird",
    "Preview", "Mail", "Pages", "Microsoft Word", "Microsoft Excel",
    "Microsoft Outlook", "AdobeAcrobat", "AdobeReader",
}  # fmt: skip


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
    # None : illisible sans droits administrateur.
    sockets: tuple[Socket, ...] | None = None
    autostart: str = ""  # ce qui le lance tout seul
    ancestors: tuple[str, ...] = ()  # du plus proche au plus lointain

    @property
    def listens(self) -> list[Socket]:
        return [s for s in self.sockets or () if s.listening]

    @property
    def remotes(self) -> list[Socket]:
        return [s for s in self.sockets or () if not s.listening and not s.local]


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
