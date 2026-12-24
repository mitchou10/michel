"""Images montrées à l'IA : leur forme dans un message, et l'essai du modèle.

Rien ici ne masque un secret visible à l'image : l'utilisateur la voit avant l'envoi.
"""

import base64
import math
import random
import re
import struct
import zlib
from dataclasses import dataclass

MAX_SIDE = 2048  # au-delà, les services réduisent eux-mêmes l'image
_COLORS = {
    "red": (220, 20, 20),
    "green": (20, 160, 60),
    "blue": (20, 60, 220),
    "yellow": (250, 220, 30),
    "black": (0, 0, 0),
    "white": (255, 255, 255),
}
PUZZLE = (
    "Voici quatre bandes de couleur. Donne leurs couleurs de haut en bas, en anglais, "
    "parmi : red, green, blue, yellow, black, white. Réponds uniquement par ces quatre "
    "mots. Si tu ne vois pas d'image, réponds : none."
)


@dataclass(frozen=True)
class Picture:
    data: bytes
    width: int
    height: int
    kind: str = "png"

    @property
    def url(self) -> str:
        return f"data:image/{self.kind};base64,{base64.b64encode(self.data).decode()}"


def content(text: str, picture: Picture) -> list[dict]:
    """Contenu d'un message avec une image, au format des services OpenAI."""
    return [
        {"type": "text", "text": text},
        {"type": "image_url", "image_url": {"url": picture.url}},
    ]


def pictured(messages) -> bool:
    return any(isinstance(message["content"], list) for message in messages)


def words(message: dict) -> str:
    """Le texte d'un message, sans son image."""
    value = message["content"]
    if isinstance(value, str):
        return value
    return "\n".join(part["text"] for part in value if part.get("type") == "text")


def without_pictures(messages) -> list[dict]:
    return [{**message, "content": words(message)} for message in messages]


def fit(width: int, height: int, limit: int = MAX_SIDE) -> tuple[int, int]:
    """Taille réduite pour tenir dans `limit`, jamais agrandie."""
    ratio = min(1, limit / max(width, height))
    return max(1, round(width * ratio)), max(1, round(height * ratio))


def region(
    start: tuple[float, float],
    end: tuple[float, float],
    shown: tuple[float, float],
    size: tuple[int, int],
) -> tuple[int, int, int, int] | None:
    """Rectangle tracé à l'écran, en pixels de l'image : gauche, haut, largeur, hauteur.

    Arrondi vers l'extérieur : ce qui est caché l'est jusqu'au bord. None s'il est vide.
    """
    sides = []
    for a, b, length, total in zip(start, end, shown, size, strict=True):
        if length <= 0:
            return None
        low, high = sorted((a, b))
        # La marge évite qu'une erreur de calcul infime ajoute un pixel.
        first = max(0, math.floor(low * total / length + 1e-6))
        last = min(total, math.ceil(high * total / length - 1e-6))
        if last - first < 1 or high - low < 2:
            return None
        sides.append((first, last - first))
    (left, width), (top, height) = sides
    return left, top, width, height


def puzzle() -> tuple[Picture, list[str]]:
    """Image de quatre bandes tirées au sort, et leurs couleurs.

    Un modèle qui ignore l'image répond quand même : il ne peut pas deviner l'ordre.
    """
    names = random.SystemRandom().sample(list(_COLORS), 4)
    side = 256
    rows = b"".join(
        (b"\0" + bytes(_COLORS[name]) * side) * (side // 4) for name in names
    )

    def chunk(name: bytes, data: bytes) -> bytes:
        total = zlib.crc32(name + data)
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", total)

    header = struct.pack(">IIBBBBB", side, side, 8, 2, 0, 0, 0)
    parts = (
        b"\x89PNG\r\n\x1a\n",
        chunk(b"IHDR", header),
        chunk(b"IDAT", zlib.compress(rows)),
        chunk(b"IEND", b""),
    )
    return Picture(b"".join(parts), side, side), names


def solved(answer: str, names: list[str]) -> bool:
    return re.findall("|".join(_COLORS), answer.casefold()) == names
