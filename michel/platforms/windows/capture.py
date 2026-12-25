"""Capture d'écran par l'outil de Windows : l'utilisateur choisit ce qu'il montre.

L'outil met l'image dans le presse-papier, comme avec Windows+Maj+S.
"""

import os
import time
from collections.abc import Callable

from gi.repository import Gdk, GLib

from michel.i18n import t
from michel.platforms.windows.overlay import Overlay, front

_PERIOD = 250  # ms
# Voir `linux/capture.py` : image, endroit où elle est gardée, erreur.
Done = Callable[[bytes, str, str], None]


def _open() -> None:
    getattr(os, "startfile")("ms-screenclip:")  # noqa: B009


def take(done: Done) -> None:
    """Ouvre l'outil de capture du système. À n'appeler qu'à la demande."""
    clipboard = Gdk.Display.get_default().get_clipboard()
    overlay = Overlay(time.monotonic())
    handler = timer = 0

    def stop() -> bool:
        """Faux si c'était déjà fini."""
        nonlocal handler, timer
        if not handler:
            return False
        clipboard.disconnect(handler)
        if timer:
            GLib.source_remove(timer)
        handler = timer = 0
        return True

    def read(source, result) -> None:
        try:
            data = source.read_texture_finish(result).save_to_png_bytes().get_data()
        except (GLib.Error, AttributeError):
            done(b"", "", t("je n'arrive pas à lire cette image"))
        else:
            done(data, "", "")

    def changed(source) -> None:
        names = source.get_formats().get_mime_types() or []
        if any(name.startswith("image/") for name in names) and stop():
            source.read_texture_async(None, read)

    def look() -> bool:
        if overlay.closed(front(), time.monotonic()) and stop():
            done(b"", "", "")  # annulée
        return GLib.SOURCE_CONTINUE

    handler = clipboard.connect("changed", changed)
    timer = GLib.timeout_add(_PERIOD, look)
    try:
        _open()
    except OSError:
        if stop():
            done(b"", "", t("le système a refusé la capture"))
