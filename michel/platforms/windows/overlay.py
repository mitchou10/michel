"""Suit l'outil de capture de Windows, qui ne dit pas quand on l'annule."""

import ntpath
from ctypes import byref

from michel.platforms.windows import proc
from michel.platforms.windows.api import NUMBER, library

_PROGRAMS = {"snippingtool.exe", "screenclippinghost.exe"}
_OPENING = 60  # secondes sans jamais voir l'outil
_CLOSING = 3  # secondes pour recevoir l'image une fois l'outil fermé


def front() -> str:
    """Nom du programme au premier plan, ou « »."""
    try:
        user, pid = library("user32"), NUMBER()
        user.GetWindowThreadProcessId(user.GetForegroundWindow(), byref(pid))
        return ntpath.basename(proc._look(pid.value).program).casefold()
    except OSError:
        return ""


class Overlay:
    def __init__(self, now: float) -> None:
        self._since = now
        self._seen = False

    def closed(self, name: str, now: float) -> bool:
        """`name` : le programme au premier plan. Vrai : plus rien à attendre."""
        if name in _PROGRAMS:
            self._seen, self._since = True, now
            return False
        return now - self._since > (_CLOSING if self._seen else _OPENING)
