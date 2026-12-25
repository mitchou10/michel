"""Le micro, par AudioToolbox. Le son reste en mémoire, jamais dans un fichier.

macOS donne un silence, sans erreur, à qui n'a pas le droit d'écouter : ce droit est
donc vérifié d'abord.
"""

import ctypes
from collections.abc import Callable
from functools import cache
from typing import Any

from michel.i18n import t
from michel.platforms.base import SOUND_LIMIT, SOUND_RATE
from michel.platforms.macos import alerts, objc
from michel.platforms.macos.objc import VOID

_REASON = "NSMicrophoneUsageDescription"  # sans elle, macOS arrête l'application
_AUDIO = "soun"
_UNKNOWN, _ALLOWED = 0, 3  # les autres réponses sont des refus
_PCM = int.from_bytes(b"lpcm")
_SIGNED_PACKED = 1 << 2 | 1 << 3
_SYSTEM, _INPUT, _GLOBAL = 1, int.from_bytes(b"dIn "), int.from_bytes(b"glob")
_PIECE = SOUND_RATE // 10 * 2  # un dixième de seconde
_NUMBER = ctypes.c_uint32


class _Format(ctypes.Structure):
    _fields_ = [
        ("rate", ctypes.c_double),
        ("kind", _NUMBER),
        ("flags", _NUMBER),
        ("packet_bytes", _NUMBER),
        ("packet_frames", _NUMBER),
        ("frame_bytes", _NUMBER),
        ("channels", _NUMBER),
        ("bits", _NUMBER),
        ("reserved", _NUMBER),
    ]


class _Buffer(ctypes.Structure):
    _fields_ = [
        ("capacity", _NUMBER),
        ("data", VOID),
        ("size", _NUMBER),
        ("user", VOID),
        ("packet_capacity", _NUMBER),
        ("packets", VOID),
        ("packet_count", _NUMBER),
    ]


class _Address(ctypes.Structure):
    _fields_ = [("what", _NUMBER), ("scope", _NUMBER), ("element", _NUMBER)]


_Received = ctypes.CFUNCTYPE(
    None, VOID, VOID, ctypes.POINTER(_Buffer), VOID, _NUMBER, VOID
)


@cache
def available() -> bool:
    """Seulement dans l'application, qui dit à macOS pourquoi elle écoute."""
    if not alerts.available():
        return False
    with objc.pool():
        bundle = objc.call(objc.named("NSBundle"), "mainBundle")
        key = objc.string(_REASON)
        return bool(objc.call(bundle, "objectForInfoDictionaryKey:", key))


def _device() -> VOID:
    objc.framework("AVFoundation")
    return objc.named("AVCaptureDevice")


def permission() -> int:
    with objc.pool():
        what = "authorizationStatusForMediaType:"
        return objc.call(_device(), what, objc.string(_AUDIO), result=ctypes.c_long)


@cache
def _answered() -> VOID:
    # Rien à faire : le micro ne s'ouvre qu'au prochain clic, jamais tout seul.
    return objc.block(lambda _granted: None, b"v@?B", ctypes.c_bool)


def _ask() -> None:
    """macOS ne pose la question qu'une fois, puis se souvient de la réponse."""
    with objc.pool():
        objc.call(
            _device(),
            "requestAccessForMediaType:completionHandler:",
            objc.string(_AUDIO),
            _answered(),
            result=None,
        )


def _plugged() -> bool:
    """Un micro est-il choisi dans les réglages de son ?"""
    found, size = _NUMBER(), _NUMBER(4)
    wrong = objc.framework("CoreAudio").AudioObjectGetPropertyData(
        _NUMBER(_SYSTEM),
        ctypes.byref(_Address(_INPUT, _GLOBAL, 0)),
        _NUMBER(0),
        None,
        ctypes.byref(size),
        ctypes.byref(found),
    )
    return not wrong and found.value != 0


@cache
def _toolbox() -> Any:
    library = objc.framework("AudioToolbox")
    # Sans ces types, les adresses de 64 bits seraient coupées en deux.
    for name, arguments in (
        ("AudioQueueNewInput", [VOID, _Received, VOID, VOID, VOID, _NUMBER, VOID]),
        ("AudioQueueAllocateBuffer", [VOID, _NUMBER, VOID]),
        ("AudioQueueEnqueueBuffer", [VOID, VOID, _NUMBER, VOID]),
        ("AudioQueueStart", [VOID, VOID]),
        ("AudioQueueStop", [VOID, ctypes.c_ubyte]),
        ("AudioQueueDispose", [VOID, ctypes.c_ubyte]),
    ):
        function = getattr(library, name)
        function.restype, function.argtypes = ctypes.c_int32, arguments
    return library


class Microphone:
    """S'ouvre à la création, et se ferme avec `close`, toujours."""

    def __init__(self, _failed: Callable[[str], None]):
        allowed = permission()
        if allowed == _UNKNOWN:
            if available():
                _ask()
            raise OSError(
                t("macOS te demande ton accord : réponds, puis reclique sur le micro")
            )
        if allowed != _ALLOWED:
            raise OSError(
                t(
                    "macOS refuse l'accès au micro. Pour l'autoriser : Réglages "
                    "Système, Confidentialité et sécurité, puis Micro"
                )
            )
        if not _plugged():
            raise OSError(t("aucun micro n'est branché"))
        self._data = bytearray()
        self._open = True
        self._queue = VOID()
        self._heard = _Received(self._received)  # à garder tant que le micro est ouvert
        self._start()

    def _start(self) -> None:
        library = _toolbox()
        sound = _Format(SOUND_RATE, _PCM, _SIGNED_PACKED, 2, 1, 2, 1, 16, 0)
        queue = ctypes.byref(self._queue)
        wrong = library.AudioQueueNewInput(
            ctypes.byref(sound), self._heard, None, None, None, 0, queue
        )
        for _ in range(3):
            piece = VOID()
            wrong = wrong or library.AudioQueueAllocateBuffer(
                self._queue, _PIECE, ctypes.byref(piece)
            )
            wrong = wrong or library.AudioQueueEnqueueBuffer(
                self._queue, piece, 0, None
            )
        wrong = wrong or library.AudioQueueStart(self._queue, None)
        if wrong:
            self.close()
            raise OSError(t("micro introuvable, ou accès refusé"))

    def _received(self, _user, queue, buffer, _when, _count, _packets) -> None:
        """Appelé dans un fil de macOS."""
        piece = buffer.contents
        if piece.size and len(self._data) < SOUND_LIMIT:
            self._data += ctypes.string_at(piece.data, piece.size)
        if self._open:
            _toolbox().AudioQueueEnqueueBuffer(queue, buffer, 0, None)

    def close(self) -> bytes:
        """Coupe le micro et rend le son : 16 bits, une voie."""
        if self._open:
            self._open = False
            if self._queue:
                _toolbox().AudioQueueStop(self._queue, 1)
                _toolbox().AudioQueueDispose(self._queue, 1)
        data, self._data = bytes(self._data), bytearray()
        return data
