"""Site d'où vient un fichier téléchargé, si le navigateur l'a noté dedans."""

from pathlib import Path
from urllib.parse import urlsplit

from michel.platforms import system


def address(path: Path) -> str:
    """Adresse du téléchargement, ou « » si elle est inconnue."""
    url = system().download_address(path)
    return url if url.startswith(("http://", "https://", "ftp://")) else ""


def site(url: str) -> str:
    """Le site seul : le reste de l'adresse contient parfois un accès privé."""
    try:
        return urlsplit(url).hostname or ""
    except ValueError:
        return ""
