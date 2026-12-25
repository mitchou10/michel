"""Windows : les règles et le site d'un téléchargement, pour l'instant."""

import os
from pathlib import Path

from michel.i18n import N
from michel.platforms.base import System

MAX_NOTE = 65_536


def address(note: str) -> str:
    """Lit la note que le navigateur attache au fichier (`Zone.Identifier`)."""
    values = dict(
        line.strip().split("=", 1) for line in note.splitlines() if "=" in line
    )
    # Le fichier d'abord, puis la page qui y menait.
    return values.get("HostUrl") or values.get("ReferrerUrl") or ""


class Windows(System):
    name = "Windows"
    key_place = N("Pas encore de trousseau sur ce système : aucune clé n'est gardée")

    def config_dir(self) -> Path:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")

    def data_dir(self) -> Path:
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")

    def download_address(self, path: Path) -> str:
        try:
            with open(f"{path}:Zone.Identifier", "rb") as file:
                return address(file.read(MAX_NOTE).decode(errors="replace"))
        except (OSError, ValueError):
            return ""
