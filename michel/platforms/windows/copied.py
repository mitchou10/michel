"""Image du presse-papier de Windows. GTK n'arrive pas toujours à la lire."""

import ctypes
import struct
import time
import zlib

from michel.platforms.windows.api import library

_BITMAP = 8  # Windows le fabrique à partir de tout autre format d'image
_MAX_PIXELS = 60_000_000
_MAX_BYTES = 4 * _MAX_PIXELS + 1024
_PLAIN, _MASKS = 0, 3
_COLORS = struct.pack("<3I", 0xFF0000, 0xFF00, 0xFF)  # rouge, vert, bleu


def _chunk(name: bytes, data: bytes) -> bytes:
    end = struct.pack(">I", zlib.crc32(name + data))
    return struct.pack(">I", len(data)) + name + data + end


def png(data: bytes) -> bytes:
    """Convertit l'image de Windows. « » si elle est abîmée ou d'un format rare."""
    if len(data) < 40:
        return b""
    head, width, height, _, bits, kind = struct.unpack_from("<IiiHHI", data)
    used = struct.unpack_from("<I", data, 32)[0]
    # Les lignes vont de bas en haut, sauf si la hauteur est négative.
    flipped, height = height > 0, abs(height)
    if head < 40 or width <= 0 or not height or width * height > _MAX_PIXELS:
        return b""
    if bits not in {24, 32} or kind not in {_PLAIN, _MASKS}:
        return b""
    if kind == _MASKS and data[40:52] != _COLORS:
        return b""
    start = head + 4 * used + (12 if kind == _MASKS and head == 40 else 0)
    size, line = bits // 8, (width * bits + 31) // 32 * 4
    if len(data) < start + line * height:
        return b""
    # La transparence est ignorée : souvent à zéro, elle rendrait l'image invisible.
    rows = bytearray()
    row = bytearray(3 * width)
    for index in reversed(range(height)) if flipped else range(height):
        begin = start + index * line
        found = data[begin : begin + size * width]
        for color in range(3):
            row[color::3] = found[2 - color :: size]
        rows += b"\0" + row
    header = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    return b"".join(
        (
            b"\x89PNG\r\n\x1a\n",
            _chunk(b"IHDR", header),
            _chunk(b"IDAT", zlib.compress(rows, 1)),
            _chunk(b"IEND", b""),
        )
    )


def _read(kind: int) -> bytes:
    memory = library("kernel32")
    handle = library("user32").GetClipboardData(kind)
    address = memory.GlobalLock(handle) if handle else None
    if not address:
        return b""
    try:
        size = memory.GlobalSize(handle)
        return ctypes.string_at(address, size) if size <= _MAX_BYTES else b""
    finally:
        memory.GlobalUnlock(handle)


def image() -> bytes:
    """L'image copiée, en PNG, ou « »."""
    try:
        user = library("user32")
        for _ in range(20):  # un autre programme peut le tenir un instant
            if user.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            return b""
        try:
            ready = _read(user.RegisterClipboardFormatW("PNG"))
            raw = b"" if ready else _read(_BITMAP)
        finally:
            user.CloseClipboard()
    except OSError:
        return b""
    return ready or png(raw)
