"""Commandes « / » de la barre : /usage, /modele…"""

import re
import unicodedata

from michel.i18n import N, t

# Nom interne (toujours accepté), nom affiché, rôle.
COMMANDS = (
    ("usage", N("/usage"), N("tokens et coût, ici et en tout")),
    ("model", N("/modele"), N("voir les modèles ou en changer")),
    ("new", N("/nouveau"), N("commencer une nouvelle conversation")),
    ("history", N("/historique"), N("reprendre une conversation")),
    ("check", N("/verifier"), N("ouvrir la page Vérifier")),
    ("capture", N("/capture"), N("capturer l'écran pour l'analyser")),
    ("processes", N("/processus"), N("voir ce qui tourne")),
    ("journal", N("/journal"), N("revoir ce que Michel a fait")),
    ("settings", N("/reglages"), N("ouvrir les réglages")),
    ("help", N("/aide"), N("ce que je sais faire")),
)


def _plain(text: str) -> str:
    """Sans accents ni majuscules : « /Modèle » vaut « /modele »."""
    letters = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in letters if not unicodedata.combining(c))


def suggest(text: str) -> list[tuple[str, str, str]]:
    """Commandes dont le nom commence par ce qui est tapé."""
    if not re.fullmatch(r"/\w*", text):
        return []
    start = _plain(text)
    return [
        (key, t(name), t(role))
        for key, name, role in COMMANDS
        if _plain(t(name)).startswith(start) or f"/{key}".startswith(start)
    ]


def parse(text: str) -> tuple[str, str] | None:
    """(commande, argument), ou None si ce n'en est pas une, comme « /etc/passwd ».

    Un début de nom suffit s'il ne désigne qu'une commande.
    """
    word, _, argument = text.strip().partition(" ")
    found = suggest(word) if len(word) > 1 else []
    exact = [c for c in found if _plain(word) in (_plain(c[1]), f"/{c[0]}")]
    if len(exact or found) != 1:
        return None
    return (exact or found)[0][0], argument.strip()
