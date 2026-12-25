"""Où est installé Michel : le dossier du projet, ou le paquet Ubuntu."""

import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROGRAM = "/usr/bin/michel"


def packaged() -> bool:
    return ROOT == Path("/usr/share/michel")


def command(option: str = "") -> str:
    if packaged():
        return f"{PROGRAM} {option}".strip()
    root = shlex.quote(f"PYTHONPATH={ROOT}")
    return f"env {root} GSK_RENDERER=cairo /usr/bin/python3 -m michel.app {option}"


def required() -> str:
    """Le bureau ignore l'entrée si le paquet a été retiré."""
    return f"TryExec={PROGRAM}\n" if packaged() else ""
