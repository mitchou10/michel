"""Place des fenêtres. macOS compte la hauteur depuis le bas de l'écran."""

import ctypes

from michel.platforms.macos import objc
from michel.platforms.macos.objc import VOID


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class _Rect(ctypes.Structure):
    _fields_ = [(name, ctypes.c_double) for name in ("x", "y", "width", "height")]


def _rect(target: VOID, name: str) -> _Rect:
    """Lu par une copie : un appel direct dépendrait du processeur."""
    found = _Rect()
    size = ctypes.c_size_t(ctypes.sizeof(found))
    value = objc.call(target, "valueForKey:", objc.string(name))
    place = VOID(ctypes.addressof(found))
    objc.call(value, "getValue:size:", place, size, result=None)
    return found


def lowered(bottom: float, height: float, grown: float, floor: float) -> float:
    """Le nouveau haut d'une fenêtre qui vient de grandir de `grown` vers le haut.

    Elle ne descend pas sous le bas de l'écran.
    """
    return bottom + height - min(grown, max(0.0, bottom - floor))


def keep_top(width: int, height: int, grown: int) -> None:
    """GTK garde le bas d'une fenêtre qui grandit : ses boutons monteraient."""
    with objc.pool():
        objc.framework("AppKit")
        app = objc.call(objc.named("NSApplication"), "sharedApplication")
        windows = objc.call(app, "windows")
        for number in range(objc.call(windows, "count", result=ctypes.c_ulong)):
            window = objc.call(windows, "objectAtIndex:", ctypes.c_ulong(number))
            frame = _rect(window, "frame")
            if (frame.width, frame.height) != (width, height):
                continue
            screen = objc.call(window, "screen")  # absent si elle est cachée
            floor = _rect(screen, "visibleFrame").y if screen else 0.0
            top = lowered(frame.y, frame.height, grown, floor)
            point = _Point(frame.x, top)
            objc.call(window, "setFrameTopLeftPoint:", point, result=None)
            return
