"""Notifications de macOS. Il ne les accepte que d'une application, avec ton accord."""

import ctypes
import itertools
import sys
from collections.abc import Callable
from functools import cache

from michel.i18n import t
from michel.models import Alert
from michel.platforms.macos import objc
from michel.platforms.macos.objc import VOID

_ALERT = 4  # demande : le droit d'afficher, sans le son
_SHOWN = 1 << 3 | 1 << 4  # dans le centre de notifications, et à l'écran
_OPENED = "com.apple.UNNotificationDefaultActionIdentifier"
_numbers = itertools.count(1)
_refused: list[Callable[[str], None]] = []
_open: dict[str, Callable[[str], None]] = {}


@cache
def available() -> bool:
    """Lancé depuis le code, Michel n'est pas une application : macOS l'arrêterait, ou
    montrerait ses alertes au nom de Python.
    """
    if not getattr(sys, "frozen", False):
        return False
    try:
        with objc.pool():
            objc.framework("Foundation")
            bundle = objc.call(objc.named("NSBundle"), "mainBundle")
            path = objc.read(objc.call(bundle, "bundlePath"))
            name = objc.call(bundle, "bundleIdentifier")
            return bool(name) and path.endswith(".app")
    except OSError:
        return False


def clicked(name: str, action: str) -> None:
    opened = _open.pop(name, None)
    if opened and action == _OPENED:
        opened("")


def _received(_self, _what, _center, response, done) -> None:
    try:
        with objc.pool():
            action = objc.read(objc.call(response, "actionIdentifier"))
            request = objc.call(objc.call(response, "notification"), "request")
            clicked(objc.read(objc.call(request, "identifier")), action)
    finally:
        objc.answer(done)


def _presented(_self, _what, _center, _notification, done) -> None:
    """Sans cela, rien ne s'affiche quand Michel est devant."""
    objc.answer(done, ctypes.c_ulong(_SHOWN))


@cache
def delegate() -> VOID:
    """L'objet que macOS prévient."""
    kind = ctypes.CFUNCTYPE(None, VOID, VOID, VOID, VOID, VOID)
    center = "userNotificationCenter:"
    return objc.make(
        "MichelAlerts",
        {
            f"{center}didReceiveNotificationResponse:withCompletionHandler:": (
                kind(_received),
                b"v@:@@@?",
            ),
            f"{center}willPresentNotification:withCompletionHandler:": (
                kind(_presented),
                b"v@:@@@?",
            ),
        },
    )


@cache
def _center() -> VOID:
    objc.framework("UserNotifications")
    kind = objc.named("UNUserNotificationCenter")
    center = objc.call(kind, "currentNotificationCenter")
    objc.call(center, "setDelegate:", delegate(), result=None)
    return center


def _decided(granted: bool, error: int | None) -> None:
    if granted:
        return
    with objc.pool():
        about = objc.call(VOID(error), "localizedDescription") if error else None
        detail = objc.read(about)
    text = t("Alertes refusées par macOS : autorise-les dans Réglages Système")
    for refused in _refused:
        refused(f"{text} ({detail})" if detail else text)


@cache
def _decision() -> VOID:
    return objc.block(_decided, b"v@?B@", ctypes.c_bool, VOID)


def ask(refused: Callable[[str], None]) -> None:
    """macOS ne pose la question qu'une fois, puis se souvient de ta réponse.

    `refused` est appelé depuis un autre fil.
    """
    _refused[:] = [refused]
    with objc.pool():
        objc.call(
            _center(),
            "requestAuthorizationWithOptions:completionHandler:",
            ctypes.c_ulong(_ALERT),
            _decision(),
            result=None,
        )


class Alerts:
    """La nouvelle alerte remplace la précédente, qui porte le même nom."""

    def __init__(self) -> None:
        self._name = f"michel-{next(_numbers)}"

    def send(self, alert: Alert, on_open: Callable[[str], None]) -> None:
        """`on_open` peut être appelé depuis un autre fil."""
        _open[self._name] = on_open
        with objc.pool():
            center = _center()
            kind = objc.named("UNMutableNotificationContent")
            content = objc.call(objc.call(kind, "new"), "autorelease")
            for what, text in (("setTitle:", alert.title), ("setBody:", alert.body)):
                objc.call(content, what, objc.string(text), result=None)
            request = objc.call(
                objc.named("UNNotificationRequest"),
                "requestWithIdentifier:content:trigger:",
                objc.string(self._name),
                content,
                VOID(),
            )
            objc.call(
                center,
                "addNotificationRequest:withCompletionHandler:",
                request,
                VOID(),
                result=None,
            )
