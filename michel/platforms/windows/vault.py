"""Clé API dans le Gestionnaire d'identification de Windows.

Peut bloquer : à appeler hors du fil GTK. La clé reste sur cette machine.
"""

import ctypes

from michel.i18n import t
from michel.platforms.windows.api import NUMBER, TEXT, last, library

_TARGET = "io.github.mitchou10.Michel/api-key"
_GENERIC, _THIS_MACHINE, _NOT_FOUND = 1, 2, 1168


class KeyringError(OSError):
    pass


class _Credential(ctypes.Structure):
    _fields_ = [
        ("flags", NUMBER),
        ("kind", NUMBER),
        ("target", TEXT),
        ("comment", TEXT),
        ("written", ctypes.c_uint64),
        ("size", NUMBER),
        ("secret", ctypes.c_void_p),
        ("persist", NUMBER),
        ("count", NUMBER),
        ("attributes", ctypes.c_void_p),
        ("alias", TEXT),
        ("user", TEXT),
    ]


def _fail() -> KeyringError:
    return KeyringError(t("trousseau inaccessible : {error}", error=last()))


def get() -> str:
    found, security = ctypes.POINTER(_Credential)(), library("advapi32")
    if not security.CredReadW(_TARGET, _GENERIC, 0, ctypes.byref(found)):
        if last() == _NOT_FOUND:
            return ""
        raise _fail()
    try:
        secret = found.contents
        return ctypes.string_at(secret.secret, secret.size).decode(errors="replace")
    finally:
        security.CredFree(found)


def store(key: str) -> None:
    data = key.encode()
    secret = ctypes.create_string_buffer(data, len(data) or 1)
    credential = _Credential(
        kind=_GENERIC,
        target=_TARGET,
        size=len(data),
        secret=ctypes.addressof(secret),
        persist=_THIS_MACHINE,
        user="Michel",
    )
    if not library("advapi32").CredWriteW(ctypes.byref(credential), 0):
        raise _fail()


def delete() -> None:
    if not library("advapi32").CredDeleteW(_TARGET, _GENERIC, 0):
        if last() != _NOT_FOUND:
            raise _fail()
