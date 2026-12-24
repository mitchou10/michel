"""Raccourcis clavier de macOS, actifs tant que Michel tourne.

`RegisterEventHotKey` ne prévient que pour les touches demandées : contrairement à une
écoute du clavier, elle ne voit rien d'autre de ce que tu tapes.
"""

import ctypes
from collections.abc import Callable

from michel.i18n import t

_CARBON = "/System/Library/Frameworks/Carbon.framework/Carbon"
_J = 0x26
_SHIFT, _OPTION, _CONTROL = 0x0200, 0x0800, 0x1000
# Commande + J sert déjà dans le Finder et les navigateurs.
KEYS = {"bar": _CONTROL | _OPTION, "clipboard": _CONTROL | _OPTION | _SHIFT}
_VOID = ctypes.c_void_p


def _code(text: str) -> int:
    """Carbon nomme tout par quatre lettres."""
    return int.from_bytes(text.encode())


class _HotKey(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


class _EventType(ctypes.Structure):
    _fields_ = [("group", ctypes.c_uint32), ("kind", ctypes.c_uint32)]


_Handler = ctypes.CFUNCTYPE(ctypes.c_int32, _VOID, _VOID, _VOID)
_kept: list = []  # sans cela, Python libérerait la fonction que macOS appelle


def _library() -> ctypes.CDLL:
    carbon = ctypes.CDLL(_CARBON)
    number, size = ctypes.c_uint32, ctypes.c_ulong
    for name, result, arguments in (
        ("GetApplicationEventTarget", _VOID, []),
        (
            "InstallEventHandler",
            ctypes.c_int32,
            [_VOID, _Handler, size, _VOID, _VOID, _VOID],
        ),
        (
            "RegisterEventHotKey",
            ctypes.c_int32,
            [number, number, _HotKey, _VOID, number, _VOID],
        ),
        (
            "GetEventParameter",
            ctypes.c_int32,
            [_VOID, number, number, _VOID, size, _VOID, _VOID],
        ),
    ):
        function = getattr(carbon, name)
        function.restype, function.argtypes = result, arguments
    return carbon


def listen(actions: dict[str, Callable[[], object]]) -> None:
    """Lève OSError si un raccourci est déjà pris. À appeler depuis le fil GTK."""
    if _kept:
        return
    carbon, names = _library(), list(KEYS)

    def pressed(_call, event, _data) -> int:
        key = _HotKey()
        failed = carbon.GetEventParameter(
            event,
            _code("----"),
            _code("hkid"),
            None,
            ctypes.sizeof(key),
            None,
            ctypes.byref(key),
        )
        if not failed and key.id < len(names):
            actions[names[key.id]]()
        return 0

    handler = _Handler(pressed)
    kind = _EventType(_code("keyb"), 5)  # 5 : touche enfoncée
    target = carbon.GetApplicationEventTarget()
    failed = carbon.InstallEventHandler(
        target, handler, 1, ctypes.byref(kind), None, None
    )
    if not failed:
        _kept.append(handler)
    for number, name in enumerate(names):
        reference = _VOID()
        failed = failed or carbon.RegisterEventHotKey(
            _J,
            KEYS[name],
            _HotKey(_code("Mchl"), number),
            target,
            0,
            ctypes.byref(reference),
        )
    if failed:
        raise OSError(t("raccourci clavier refusé par macOS ({code})", code=failed))
