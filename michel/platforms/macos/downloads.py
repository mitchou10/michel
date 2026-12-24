"""Adresse notée par le navigateur dans un fichier téléchargé."""

import os
import plistlib
import subprocess
from pathlib import Path

_XATTR = "/usr/bin/xattr"  # `os.getxattr` n'existe que sous Linux
_NAME = "com.apple.metadata:kMDItemWhereFroms"


def parse(text: str) -> str:
    """Première adresse d'une liste binaire, donnée en hexadécimal."""
    try:
        values = plistlib.loads(bytes.fromhex(text))
    except Exception:  # contenu libre : `plistlib` échoue de bien des façons
        return ""
    if not isinstance(values, list):
        return ""
    # Le fichier d'abord, puis la page qui y menait.
    return next((v for v in values if isinstance(v, str) and v), "")


def address(path: Path) -> str:
    try:
        done = subprocess.run(
            [_XATTR, "-p", "-x", _NAME, os.path.abspath(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return parse(done.stdout) if done.returncode == 0 else ""
