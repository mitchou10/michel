"""Réunit des images PNG en une icône Windows : icon.py ICONE.ico 16.png 32.png …"""

import struct
import sys
from pathlib import Path


def bundle(images: list[bytes]) -> bytes:
    head, body = struct.pack("<3H", 0, 1, len(images)), b""
    start = len(head) + 16 * len(images)
    for image in images:
        width, height = struct.unpack(">2I", image[16:24])  # l'en-tête d'un PNG
        # 256 ne tient pas dans un octet : le format l'écrit 0.
        size = (width % 256, height % 256, 0, 0, 1, 32, len(image), start + len(body))
        head += struct.pack("<4B2H2I", *size)
        body += image
    return head + body


if __name__ == "__main__":
    target, *sources = map(Path, sys.argv[1:])
    target.write_bytes(bundle([source.read_bytes() for source in sources]))
