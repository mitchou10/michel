"""Alertes de Windows : une icône près de l'horloge, le temps du message.

Windows exige une fenêtre pour recevoir le clic. Elle reste invisible, dans son fil.
"""

import atexit
import ctypes
import queue
import threading
from collections.abc import Callable
from ctypes import byref, wintypes

from michel.models import Alert
from michel.platforms.windows.api import HANDLE, NUMBER, TEXT, failure, library

_ADD, _DELETE = 0, 2
_FLAGS = 0x1 | 0x2 | 0x4 | 0x10  # message, icône, nom, texte
_ANSWER = 0x8000 + 1  # le numéro sous lequel Windows nous répond
_HIDDEN, _TIMEOUT, _CLICKED, _ICON_CLICKED = 0x403, 0x404, 0x405, 0x202
_WARNING, _ERROR, _QUIET = 2, 3, 0x80
_MESSAGES_ONLY = HANDLE(-3)
_PROCEDURE = -4
_OWN_ICON, _SHIELD = 1, 32518


class Notice(ctypes.Structure):
    _fields_ = [
        ("size", NUMBER),
        ("window", HANDLE),
        ("number", NUMBER),
        ("flags", NUMBER),
        ("answer", NUMBER),
        ("icon", HANDLE),
        ("tip", ctypes.c_wchar * 128),
        ("state", NUMBER),
        ("mask", NUMBER),
        ("text", ctypes.c_wchar * 256),
        ("version", NUMBER),
        ("title", ctypes.c_wchar * 64),
        ("kind", NUMBER),
        ("guid", ctypes.c_ubyte * 16),
        ("large", HANDLE),
    ]


def short(text: str, size: int) -> str:
    """Windows compte en UTF-16 : un émoji y prend deux places, et une pour la fin."""
    data = text.encode("utf-16-le", errors="replace")
    if len(data) // 2 < size:
        return text
    return data[: (size - 2) * 2].decode("utf-16-le", errors="ignore") + "…"


def notice(alert: Alert, number: int, window: int, icon: int | None) -> Notice:
    return Notice(
        size=ctypes.sizeof(Notice),
        window=window,
        number=number,
        flags=_FLAGS,
        answer=_ANSWER,
        icon=icon,
        tip="Michel",
        text=short(alert.body, 256),
        title=short(alert.title, 64),
        kind=_ERROR if alert.dangerous else _WARNING | _QUIET,
    )


def _icon() -> int | None:
    user, here = library("user32"), library("kernel32").GetModuleHandleW(None)
    return user.LoadIconW(here, _OWN_ICON) or user.LoadIconW(None, _SHIELD)


class Alerts:
    """La nouvelle alerte remplace la précédente."""

    def __init__(self) -> None:
        self._window = self._number = 0
        self._notice: Notice | None = None
        self._open: Callable[[str], None] | None = None

    def send(self, alert: Alert, on_open: Callable[[str], None]) -> None:
        """`on_open` est appelé depuis un autre fil."""
        if not self._window:
            self._window = self._start()
            atexit.register(self._clear)  # sinon l'icône reste jusqu'à son survol
        self._clear()
        self._open = on_open
        self._number += 1
        self._notice = notice(alert, self._number, self._window, _icon())
        if not library("shell32").Shell_NotifyIconW(_ADD, byref(self._notice)):
            self._notice = None
            raise failure()

    def _clear(self) -> None:
        last, self._notice, self._open = self._notice, None, None
        if last:
            library("shell32").Shell_NotifyIconW(_DELETE, byref(last))

    def _start(self) -> int:
        answer: queue.Queue = queue.Queue()
        threading.Thread(target=self._wait, args=(answer,), daemon=True).start()
        window = answer.get(timeout=10)
        if isinstance(window, OSError):
            raise window
        return window

    def _wait(self, answer: queue.Queue) -> None:
        kind = getattr(ctypes, "WINFUNCTYPE")(  # noqa: B009
            ctypes.c_ssize_t, HANDLE, NUMBER, HANDLE, HANDLE
        )
        procedure = kind(self._receive)  # à garder tant que la fenêtre existe
        try:
            user = library("user32")
            window = user.CreateWindowExW(
                0, TEXT("STATIC"), None, 0, 0, 0, 0, 0, _MESSAGES_ONLY, None, None, None
            )
            if not window:
                raise failure()
            user.SetWindowLongPtrW(
                window, _PROCEDURE, ctypes.cast(procedure, HANDLE).value
            )
        except OSError as error:
            answer.put(error)
            return
        answer.put(window)
        message = wintypes.MSG()
        while user.GetMessageW(byref(message), None, 0, 0) > 0:
            user.DispatchMessageW(byref(message))

    def _receive(self, window, number, first, second) -> int:
        if number != _ANSWER:
            return library("user32").DefWindowProcW(window, number, first, second)
        if first == self._number:  # sinon, la fin d'une alerte déjà remplacée
            self._answered(second or 0)
        return 0

    def _answered(self, what: int) -> None:
        opened, last = self._open, self._notice
        if what in {_CLICKED, _ICON_CLICKED}:
            self._clear()
            if opened:
                opened("")
        elif what in {_HIDDEN, _TIMEOUT} and last and last.kind != _ERROR:
            self._clear()  # une alerte grave garde son icône jusqu'à ce que tu la voies
