"""Clés des services dans le Trousseau de macOS.

Peut bloquer : à appeler hors du fil GTK.

La commande `security` n'est pas utilisée : la clé serait visible dans la liste des
processus, et tout programme pourrait ensuite la relire par cette même commande.
"""

import ctypes
from typing import Any

from michel.i18n import t
from michel.platforms.base import AI_KEY, KEY_LABELS

_SERVICE = "io.github.mitchou10.Michel"
_NOT_FOUND = -25300
_FRAMEWORKS = "/System/Library/Frameworks"
_UTF8 = 0x08000100
_VOID = ctypes.c_void_p


class KeyringError(OSError):
    pass


class _Keychain:
    """Le strict nécessaire de CoreFoundation et de Security."""

    def __init__(self) -> None:
        self._core = core = ctypes.CDLL(
            f"{_FRAMEWORKS}/CoreFoundation.framework/CoreFoundation"
        )
        self._security = security = ctypes.CDLL(
            f"{_FRAMEWORKS}/Security.framework/Security"
        )
        size = ctypes.c_long
        # Sans ces types, les adresses de 64 bits seraient coupées en deux.
        for library, name, result, arguments in (
            (
                core,
                "CFStringCreateWithCString",
                _VOID,
                [_VOID, _BYTES, ctypes.c_uint32],
            ),
            (core, "CFDataCreate", _VOID, [_VOID, _BYTES, size]),
            (core, "CFDataGetLength", size, [_VOID]),
            (core, "CFDataGetBytePtr", _VOID, [_VOID]),
            (core, "CFDictionaryCreateMutable", _VOID, [_VOID, size, _VOID, _VOID]),
            (core, "CFDictionarySetValue", None, [_VOID, _VOID, _VOID]),
            (core, "CFRelease", None, [_VOID]),
            (security, "SecItemAdd", ctypes.c_int32, [_VOID, _VOID]),
            (security, "SecItemUpdate", ctypes.c_int32, [_VOID, _VOID]),
            (security, "SecItemDelete", ctypes.c_int32, [_VOID]),
            (security, "SecItemCopyMatching", ctypes.c_int32, [_VOID, _VOID]),
        ):
            function = getattr(library, name)
            function.restype, function.argtypes = result, arguments

    def _constant(self, name: str) -> Any:
        library = self._core if name.startswith("kCF") else self._security
        return _VOID.in_dll(library, name)

    def _dictionary(self, values: dict[str, Any]) -> Any:
        core = self._core
        # Ces deux tables sont des structures : c'est leur adresse qu'il faut donner.
        tables = [
            ctypes.addressof(
                ctypes.c_char.in_dll(core, f"kCFTypeDictionary{x}CallBacks")
            )
            for x in ("Key", "Value")
        ]
        result = core.CFDictionaryCreateMutable(None, 0, *tables)
        for name, value in values.items():
            made = None
            if isinstance(value, bytes):
                made = core.CFDataCreate(None, value, len(value))
            elif not value.startswith("kSec") and not value.startswith("kCF"):
                made = core.CFStringCreateWithCString(None, value.encode(), _UTF8)
            core.CFDictionarySetValue(
                result, self._constant(name), made or self._constant(value)
            )
            if made:
                core.CFRelease(made)  # le dictionnaire garde la sienne
        return result

    def call(self, name: str, *dictionaries: dict[str, Any]) -> int:
        made = [self._dictionary(values) for values in dictionaries]
        try:
            extra = [None] if name == "SecItemAdd" else []
            return getattr(self._security, name)(*made, *extra)
        finally:
            for item in made:
                self._core.CFRelease(item)

    def read(self, query: dict[str, Any]) -> tuple[int, bytes]:
        made, found = self._dictionary(query), _VOID()
        try:
            status = self._security.SecItemCopyMatching(made, ctypes.byref(found))
        finally:
            self._core.CFRelease(made)
        if status or not found:
            return status, b""
        try:
            size = self._core.CFDataGetLength(found)
            return 0, ctypes.string_at(self._core.CFDataGetBytePtr(found), size)
        finally:
            self._core.CFRelease(found)


_BYTES = ctypes.c_char_p
_keychain: _Keychain | None = None


def _open() -> _Keychain:
    global _keychain
    if _keychain is None:
        _keychain = _Keychain()
    return _keychain


def _query(name: str) -> dict[str, Any]:
    return {
        "kSecClass": "kSecClassGenericPassword",
        "kSecAttrService": _SERVICE,
        "kSecAttrAccount": name,
    }


def _check(status: int) -> None:
    if status:
        raise KeyringError(t("trousseau inaccessible : {error}", error=status))


def get(name: str = AI_KEY) -> str:
    status, data = _open().read(_query(name) | {"kSecReturnData": "kCFBooleanTrue"})
    if status == _NOT_FOUND:
        return ""
    _check(status)
    return data.decode(errors="replace")


def store(key: str, name: str = AI_KEY) -> None:
    value = {"kSecValueData": key.encode()}
    status = _open().call("SecItemUpdate", _query(name), value)
    if status == _NOT_FOUND:
        label = {"kSecAttrLabel": KEY_LABELS[name]}
        status = _open().call("SecItemAdd", _query(name) | label | value)
    _check(status)


def delete(name: str = AI_KEY) -> None:
    status = _open().call("SecItemDelete", _query(name))
    if status != _NOT_FOUND:
        _check(status)
