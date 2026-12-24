"""Site d'où vient un fichier téléchargé, si le navigateur l'a noté dedans."""

import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

_GIO = "/usr/bin/gio"
_GIO_NAME = "metadata::download-uri"
_XATTR = "user.xdg.origin.url"


def _noted(path: Path) -> str:
    try:
        return os.getxattr(path, _XATTR).decode(errors="replace")
    except OSError:
        pass
    try:
        output = subprocess.run(
            [_GIO, "info", "-a", _GIO_NAME, "--", str(path)],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=5,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    for line in output.splitlines():
        name, _, value = line.strip().partition(": ")
        if name == _GIO_NAME:
            return value
    return ""


def address(path: Path) -> str:
    """Adresse du téléchargement, ou « » si elle est inconnue."""
    url = _noted(path)
    return url if url.startswith(("http://", "https://", "ftp://")) else ""


def site(url: str) -> str:
    """Le site seul : le reste de l'adresse contient parfois un accès privé."""
    try:
        return urlsplit(url).hostname or ""
    except ValueError:
        return ""
