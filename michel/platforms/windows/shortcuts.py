"""Raccourcis clavier de Windows, actifs tant que Michel tourne.

`RegisterHotKey` ne prévient que pour les touches demandées : contrairement à une écoute
du clavier, elle ne voit rien d'autre de ce que tu tapes.
"""

import queue
import threading
from collections.abc import Callable
from ctypes import byref, wintypes

from michel.i18n import t
from michel.platforms.windows.api import last, library

_J = 0x4A
_ALT, _CONTROL, _SHIFT, _ONCE = 0x1, 0x2, 0x4, 0x4000
_PRESSED = 0x0312
# Windows + J sert déjà au système.
KEYS = {
    "bar": _CONTROL | _ALT | _ONCE,
    "clipboard": _CONTROL | _ALT | _SHIFT | _ONCE,
}
_started = False


def _wait(actions: dict[str, Callable[[], object]], answer: queue.Queue) -> None:
    """Windows prévient le fil qui a demandé le raccourci : il lui en faut un à lui."""
    names = list(KEYS)
    try:
        user = library("user32")
        for number, name in enumerate(names):
            if not user.RegisterHotKey(None, number, KEYS[name], _J):
                code = last()
                for done in range(number):
                    user.UnregisterHotKey(None, done)
                text = t("raccourci clavier refusé par Windows ({code})", code=code)
                raise OSError(text)
    except OSError as error:
        answer.put(error)
        return
    answer.put(None)
    message = wintypes.MSG()
    while user.GetMessageW(byref(message), None, 0, 0) > 0:
        if message.message == _PRESSED and message.wParam < len(names):
            actions[names[message.wParam]]()


def listen(actions: dict[str, Callable[[], object]]) -> None:
    """Lève OSError si un raccourci est déjà pris. Les actions sont appelées depuis un
    autre fil : elles doivent seulement prévenir l'interface.
    """
    global _started
    if _started:
        return
    answer: queue.Queue = queue.Queue()
    threading.Thread(target=_wait, args=(actions, answer), daemon=True).start()
    if error := answer.get(timeout=10):
        raise error
    _started = True
