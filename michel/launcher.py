"""Lanceur qui place Michel dans la liste des applications, avec son icône."""

import os
import re
from pathlib import Path

_ID = "io.github.mitchou10.Michel"
_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ICON = Path(__file__).resolve().parent / "icons" / "dot.svg"


def path() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "applications" / f"{_ID}.desktop"


def installed() -> bool:
    return path().is_file()


def _write(text: str) -> None:
    path().parent.mkdir(parents=True, exist_ok=True)
    temporary = path().with_suffix(".tmp")
    temporary.write_text(text)
    temporary.replace(path())


def add(icon: Path = DEFAULT_ICON) -> None:
    _write(
        "[Desktop Entry]\nType=Application\nName=Michel\n"
        "Comment=Assistant de confiance\nExec=/usr/bin/python3 -m michel.app\n"
        f"Path={_ROOT}\nIcon={icon}\nCategories=Utility;\n"
    )


def set_icon(icon: Path) -> None:
    """Change seulement l'icône : le reste a pu être modifié à la main."""
    if not installed():
        return
    before = path().read_text()
    line = f"Icon={icon}"
    after = re.sub(r"^Icon=.*$", lambda _: line, before, count=1, flags=re.M)
    if after != before:
        _write(after)


def remove() -> None:
    path().unlink(missing_ok=True)


if __name__ == "__main__":
    add()
