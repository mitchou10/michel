"""Joue un son gardé en mémoire, par `PlaySound`."""

import threading

from michel.i18n import t
from michel.platforms.program import seconds
from michel.platforms.windows.api import library

_ASYNC, _NO_BEEP, _MEMORY = 0x1, 0x2, 0x4


class Player:
    """Un son. `play` attend la fin, `stop` l'arrête depuis un autre fil."""

    def __init__(self) -> None:
        self._stopped = threading.Event()

    def play(self, sound: bytes) -> None:
        """`sound` : au format WAV."""
        length = seconds(sound)
        if self._stopped.is_set():
            return
        winmm = library("winmm")
        # Windows ne dit pas quand c'est fini : on attend la durée du son.
        if not winmm.PlaySoundW(sound, None, _MEMORY | _ASYNC | _NO_BEEP):
            raise OSError(t("je n'arrive pas à jouer ce son"))
        self._stopped.wait(length + 0.3)
        # Avant de rendre `sound`, que Windows lit encore.
        winmm.PlaySoundW(None, None, 0)

    def stop(self) -> None:
        self._stopped.set()
