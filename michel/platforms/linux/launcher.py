"""Lanceur qui place Michel dans la liste des applications, avec son icône."""

import os
import re
from pathlib import Path

from michel.i18n import N
from michel.platforms.linux.place import PROGRAM, ROOT, packaged, required

PRESENT = N("Le dock et Alt+Tab montrent aussi cette icône")
ABSENT = N("Ajoute un lanceur, avec cette icône, dans ton dossier personnel")
_ID = "io.github.mitchou10.Michel"
DEFAULT_ICON = ROOT / "michel/icons/dot.svg"


def path() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "applications" / f"{_ID}.desktop"


def installed() -> bool:
    return path().is_file()


def offered() -> bool:
    """Le paquet fournit déjà un lanceur : seul le tien, qui le cache, se retire."""
    return installed() or not packaged()


def _write(text: str) -> None:
    path().parent.mkdir(parents=True, exist_ok=True)
    temporary = path().with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path())


def add(icon: Path = DEFAULT_ICON) -> None:
    run = f"{PROGRAM}\n{required()}"
    if not packaged():
        run = f"/usr/bin/python3 -m michel.app\nPath={ROOT}\n"
    _write(
        "[Desktop Entry]\nType=Application\nName=Michel\n"
        f"Comment=Assistant de confiance\nExec={run}Icon={icon}\nCategories=Utility;\n"
    )


def set_icon(icon: Path) -> None:
    """Change seulement l'icône : le reste a pu être modifié à la main."""
    if not installed():
        if packaged() and icon != DEFAULT_ICON:
            add(icon)  # à la place de celui du paquet, qu'on ne peut pas modifier
        return
    before = path().read_text(encoding="utf-8")
    line = f"Icon={icon}"
    after = re.sub(r"^Icon=.*$", lambda _: line, before, count=1, flags=re.M)
    if after != before:
        _write(after)


def remove() -> None:
    path().unlink(missing_ok=True)
