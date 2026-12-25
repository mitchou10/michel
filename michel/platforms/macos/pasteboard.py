"""Presse-papier de macOS, qui ne prévient pas quand il change.

`mark` ne lit qu'un compteur : le texte n'est lu qu'après une nouvelle copie.
"""

import ctypes

from michel.platforms.macos import objc

_TEXT = "public.utf8-plain-text"
# Ce que les gestionnaires de mots de passe ajoutent à une copie : nspasteboard.org
_SECRET = ("org.nspasteboard.ConcealedType", "org.nspasteboard.TransientType")


def _board() -> objc.VOID:
    objc.framework("AppKit")
    return objc.call(objc.named("NSPasteboard"), "generalPasteboard")


def mark() -> int:
    with objc.pool():
        return objc.call(_board(), "changeCount", result=ctypes.c_long)


def text() -> str:
    """Le texte copié, ou « » si ce n'en est pas, ou s'il est marqué secret."""
    with objc.pool():
        board = _board()
        types = objc.call(board, "types")
        for name in _SECRET:
            if types and objc.call(
                types, "containsObject:", objc.string(name), result=ctypes.c_bool
            ):
                return ""
        return objc.read(objc.call(board, "stringForType:", objc.string(_TEXT)))
