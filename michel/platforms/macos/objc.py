"""Appels aux objets de macOS, écrits en Objective-C, sans rien installer de plus."""

import ctypes
from collections.abc import Callable, Generator
from contextlib import contextmanager
from functools import cache
from typing import Any

VOID = ctypes.c_void_p
_FRAMEWORKS = "/System/Library/Frameworks"
_GLOBAL, _SIGNED = 1 << 28, 1 << 30
_INVOKE = 16  # place de la fonction dans un bloc
_kept: list = []  # ce que macOS peut appeler à tout moment ne doit pas être libéré


@cache
def _runtime() -> Any:
    runtime = ctypes.CDLL("/usr/lib/libobjc.dylib")
    # Sans ces types, les adresses de 64 bits seraient coupées en deux.
    for name, result, arguments in (
        ("objc_getClass", VOID, [ctypes.c_char_p]),
        ("sel_registerName", VOID, [ctypes.c_char_p]),
        ("objc_autoreleasePoolPush", VOID, []),
        ("objc_autoreleasePoolPop", None, [VOID]),
        ("objc_allocateClassPair", VOID, [VOID, ctypes.c_char_p, ctypes.c_size_t]),
        ("objc_registerClassPair", None, [VOID]),
        ("class_addMethod", ctypes.c_bool, [VOID, VOID, VOID, ctypes.c_char_p]),
    ):
        function = getattr(runtime, name)
        function.restype, function.argtypes = result, arguments
    return runtime


@cache
def framework(name: str) -> Any:
    return ctypes.CDLL(f"{_FRAMEWORKS}/{name}.framework/{name}")


def named(name: str) -> VOID:
    """La classe de ce nom. Sa bibliothèque doit être chargée."""
    found = _runtime().objc_getClass(name.encode())
    if not found:
        raise OSError(name)
    return VOID(found)


def call(target: Any, what: str, *arguments: Any, result: Any = VOID) -> Any:
    """`[target what:…]`. Chaque argument porte son type ctypes."""
    kind = ctypes.CFUNCTYPE(result, VOID, VOID, *(type(a) for a in arguments))
    send = ctypes.cast(_runtime().objc_msgSend, kind)
    answer = send(target, _runtime().sel_registerName(what.encode()), *arguments)
    return VOID(answer) if result is VOID else answer


def string(text: str) -> VOID:
    data = ctypes.c_char_p(text.encode(errors="replace"))
    return call(named("NSString"), "stringWithUTF8String:", data)


def read(text: Any) -> str:
    if not text:
        return ""
    data = call(text, "UTF8String", result=ctypes.c_char_p)
    return (data or b"").decode(errors="replace")


@contextmanager
def pool() -> Generator[None]:
    """Libère à la fin les objets créés dans le bloc `with`."""
    mark = _runtime().objc_autoreleasePoolPush()
    try:
        yield
    finally:
        _runtime().objc_autoreleasePoolPop(mark)


class _About(ctypes.Structure):
    _fields_ = [
        ("reserved", ctypes.c_ulong),
        ("size", ctypes.c_ulong),
        ("signature", ctypes.c_char_p),
    ]


class _Block(ctypes.Structure):
    _fields_ = [
        ("kind", VOID),
        ("flags", ctypes.c_int),
        ("reserved", ctypes.c_int),
        ("invoke", VOID),
        ("about", ctypes.POINTER(_About)),
    ]


def block(function: Callable[..., None], signature: bytes, *types: Any) -> VOID:
    """Un bloc que macOS appellera. Il est gardé pour toujours : à créer une fois."""
    made = ctypes.CFUNCTYPE(None, VOID, *types)(lambda _block, *rest: function(*rest))
    about = _About(0, ctypes.sizeof(_Block), signature)
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    kind = ctypes.addressof(ctypes.c_char.in_dll(system, "_NSConcreteGlobalBlock"))
    built = _Block(
        kind,
        _GLOBAL | _SIGNED,
        0,
        ctypes.cast(made, VOID),
        ctypes.pointer(about),
    )
    _kept.append((made, about, built))
    return VOID(ctypes.addressof(built))


def answer(given: int, *values: Any) -> None:
    """Appelle un bloc reçu de macOS."""
    invoke = ctypes.c_size_t.from_address(given + _INVOKE).value
    ctypes.CFUNCTYPE(None, VOID, *(type(v) for v in values))(invoke)(given, *values)


def make(name: str, methods: dict[str, tuple[Any, bytes]]) -> VOID:
    """Un objet d'une nouvelle classe. `methods` : nom -> (fonction ctypes, types)."""
    runtime = _runtime()
    kind = runtime.objc_allocateClassPair(named("NSObject"), name.encode(), 0)
    if not kind:
        raise OSError(name)
    for what, (function, types) in methods.items():
        _kept.append(function)
        runtime.class_addMethod(
            kind,
            runtime.sel_registerName(what.encode()),
            ctypes.cast(function, VOID),
            types,
        )
    runtime.objc_registerClassPair(kind)
    return call(VOID(kind), "new")
