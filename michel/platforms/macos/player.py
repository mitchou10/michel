"""Joue un son gardé en mémoire, par AVFoundation."""

import ctypes
import threading
import time

from michel.i18n import t
from michel.platforms.macos import objc
from michel.platforms.program import seconds


class Player:
    """Un son. `play` attend la fin, `stop` l'arrête depuis un autre fil."""

    def __init__(self) -> None:
        self._stopped = threading.Event()

    def play(self, sound: bytes) -> None:
        """`sound` : au format WAV."""
        limit = time.monotonic() + seconds(sound) + 2  # si macOS ne dit pas la fin
        with objc.pool():
            objc.framework("AVFoundation")
            size = ctypes.c_ulong(len(sound))
            data = objc.call(
                objc.named("NSData"),
                "dataWithBytes:length:",
                ctypes.c_char_p(sound),
                size,
            )
            player = objc.call(
                objc.call(objc.named("AVAudioPlayer"), "alloc"),
                "initWithData:error:",
                data,
                objc.VOID(),
            )
            if not player:
                raise OSError(t("je n'arrive pas à jouer ce son"))
            try:
                if not objc.call(player, "play", result=ctypes.c_bool):
                    raise OSError(t("je n'arrive pas à jouer ce son"))
                while time.monotonic() < limit and not self._stopped.wait(0.05):
                    if not objc.call(player, "isPlaying", result=ctypes.c_bool):
                        break
                objc.call(player, "stop", result=None)
            finally:
                objc.call(player, "release", result=None)

    def stop(self) -> None:
        self._stopped.set()
