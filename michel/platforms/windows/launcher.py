"""Raccourci de Michel dans le menu Démarrer, pour cet utilisateur seulement."""

import ctypes
import os
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from michel.i18n import N
from michel.platforms.windows.api import NUMBER, TEXT, failure, library
from michel.platforms.windows.startup import program_here

PRESENT = N("Michel est dans le menu Démarrer")
ABSENT = N("Ajoute Michel au menu Démarrer")
_POINTER = ctypes.c_void_p
_LINK = uuid.UUID("00021401-0000-0000-c000-000000000046").bytes_le
_ILINK = uuid.UUID("000214f9-0000-0000-c000-000000000046").bytes_le
_IFILE = uuid.UUID("0000010b-0000-0000-c000-000000000046").bytes_le
# Place de chaque fonction dans l'objet de Windows.
_QUERY, _RELEASE, _SAVE = 0, 2, 6
_ABOUT, _FOLDER, _ARGUMENTS, _PATH = 7, 9, 11, 20


def path() -> Path:
    base = os.environ.get("APPDATA") or Path.home() / "AppData/Roaming"
    return Path(base) / "Microsoft/Windows/Start Menu/Programs/Michel.lnk"


def installed() -> bool:
    return path().is_file()


def offered() -> bool:
    return True


def _call(thing: Any, place: int, *arguments: Any) -> int:
    table = ctypes.cast(thing, ctypes.POINTER(ctypes.POINTER(_POINTER))).contents
    types = [type(argument) for argument in arguments]
    kind = getattr(ctypes, "WINFUNCTYPE")(ctypes.c_int32, _POINTER, *types)  # noqa: B009
    return kind(table[place])(thing, *arguments)


def _check(code: int) -> None:
    if code < 0:
        raise failure(code)


@contextmanager
def _link() -> Generator[Any]:
    ole = library("ole32")
    # Positif ou nul : à défaire. Négatif : ce fil sert déjà, réglé autrement.
    ready = ole.CoInitializeEx(None, 2) >= 0
    link = _POINTER()
    try:
        _check(ole.CoCreateInstance(_LINK, None, 1, _ILINK, ctypes.byref(link)))
        try:
            yield link
        finally:
            _call(link, _RELEASE)
    finally:
        if ready:
            ole.CoUninitialize()


def add(_icon: Path | None = None) -> None:
    """Le menu montre l'icône du programme : il ne sait pas lire celle des réglages."""
    program, arguments = program_here()
    path().parent.mkdir(parents=True, exist_ok=True)
    with _link() as link:
        for place, text in (
            (_PATH, str(program)),
            (_ARGUMENTS, arguments),
            (_FOLDER, str(program.parent)),
            (_ABOUT, "Assistant de confiance"),
        ):
            _check(_call(link, place, TEXT(text)))
        file, wanted = _POINTER(), ctypes.create_string_buffer(_IFILE, 16)
        _check(
            _call(
                link,
                _QUERY,
                _POINTER(ctypes.addressof(wanted)),
                _POINTER(ctypes.addressof(file)),
            )
        )
        try:
            _check(_call(file, _SAVE, TEXT(str(path())), NUMBER(1)))
        finally:
            _call(file, _RELEASE)


def set_icon(_icon: Path) -> None:
    """Rien à changer : voir `add`."""


def remove() -> None:
    path().unlink(missing_ok=True)
