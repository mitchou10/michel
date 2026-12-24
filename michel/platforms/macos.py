"""macOS : commandes et quarantaine seulement, pour l'instant."""

from pathlib import Path

from michel.platforms.posix import Posix


class MacOS(Posix):
    name = "macOS"

    def config_dir(self) -> Path:
        return Path.home() / "Library/Application Support"

    def data_dir(self) -> Path:
        return Path.home() / "Library/Application Support"
