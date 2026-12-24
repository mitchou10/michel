"""Adresse notée dans un fichier téléchargé, par le navigateur ou par GNOME."""

import os
import subprocess
from pathlib import Path

_GIO = "/usr/bin/gio"
_GIO_NAME = "metadata::download-uri"
_XATTR = "user.xdg.origin.url"


def address(path: Path) -> str:
    try:
        return os.getxattr(path, _XATTR).decode(errors="replace")
    except OSError:
        pass
    try:
        output = subprocess.run(
            [_GIO, "info", "-a", _GIO_NAME, "--", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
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
