"""Le micro, par `waveIn`. Le son reste en mémoire, jamais dans un fichier.

Bloqué dans les réglages, il peut ne donner qu'un silence : ils sont donc lus d'abord.
"""

import ctypes
from collections.abc import Callable
from ctypes import byref, sizeof
from typing import Any

from michel.i18n import t
from michel.platforms.base import SOUND_LIMIT, SOUND_RATE
from michel.platforms.windows import startup
from michel.platforms.windows.api import HANDLE, NUMBER, library

_PCM = 1
_CHOSEN = 0xFFFFFFFF  # le micro choisi dans les réglages de son
# Les choix de « Confidentialité et sécurité », « Microphone ».
_CHOICES = (
    r"Software\Microsoft\Windows\CurrentVersion"
    r"\CapabilityAccessManager\ConsentStore\microphone"
)


class _Format(ctypes.Structure):
    _fields_ = [
        ("kind", ctypes.c_uint16),
        ("channels", ctypes.c_uint16),
        ("rate", NUMBER),
        ("bytes_per_second", NUMBER),
        ("frame_bytes", ctypes.c_uint16),
        ("bits", ctypes.c_uint16),
        ("more", ctypes.c_uint16),
    ]


class _Piece(ctypes.Structure):
    _fields_ = [
        ("data", HANDLE),
        ("size", NUMBER),
        ("recorded", NUMBER),
        ("user", ctypes.c_size_t),
        ("flags", NUMBER),
        ("loops", NUMBER),
        ("next", HANDLE),
        ("reserved", ctypes.c_size_t),
    ]


def _choices() -> list[Any]:
    """Pour tout le PC, pour cette personne, puis pour les applications de bureau."""
    registry = startup._registry()
    found = []
    for root, key in (
        (registry.HKEY_LOCAL_MACHINE, _CHOICES),
        (registry.HKEY_CURRENT_USER, _CHOICES),
        (registry.HKEY_CURRENT_USER, rf"{_CHOICES}\NonPackaged"),
    ):
        try:
            with registry.OpenKey(root, key) as opened:
                found.append(registry.QueryValueEx(opened, "Value")[0])
        except OSError:
            continue  # jamais choisi, ou un Windows qui ne connaît pas ce réglage
    return found


class Microphone:
    """S'ouvre à la création, et se ferme avec `close`, toujours."""

    def __init__(self, _failed: Callable[[str], None]):
        if "Deny" in _choices():
            raise OSError(
                t(
                    "Windows refuse l'accès au micro. Pour l'autoriser : Paramètres, "
                    "Confidentialité et sécurité, puis Microphone"
                )
            )
        self._sound = library("winmm")
        if not self._sound.waveInGetNumDevs():
            raise OSError(t("aucun micro n'est branché"))
        self._handle = HANDLE()
        # Assez pour tout le son : Windows le remplit seul, puis s'arrête.
        self._data = ctypes.create_string_buffer(SOUND_LIMIT)
        self._piece = _Piece(ctypes.addressof(self._data), SOUND_LIMIT)
        self._start()

    def _start(self) -> None:
        sound = _Format(_PCM, 1, SOUND_RATE, SOUND_RATE * 2, 2, 16, 0)
        wrong = self._sound.waveInOpen(
            byref(self._handle), _CHOSEN, byref(sound), None, None, 0
        )
        if not wrong:
            piece = byref(self._piece), sizeof(self._piece)
            wrong = (
                self._sound.waveInPrepareHeader(self._handle, *piece)
                or self._sound.waveInAddBuffer(self._handle, *piece)
                or self._sound.waveInStart(self._handle)
            )
        if wrong:
            self.close()
            raise OSError(t("micro introuvable, ou accès refusé"))

    def close(self) -> bytes:
        """Coupe le micro et rend le son : 16 bits, une voie."""
        if not self._handle:
            return b""
        handle, self._handle = self._handle, HANDLE()
        self._sound.waveInStop(handle)
        self._sound.waveInReset(handle)  # Windows rend le tampon
        self._sound.waveInUnprepareHeader(
            handle, byref(self._piece), sizeof(self._piece)
        )
        self._sound.waveInClose(handle)
        return ctypes.string_at(self._data, self._piece.recorded)
