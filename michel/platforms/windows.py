"""Windows : les règles communes seulement, pour l'instant."""

import os
from pathlib import Path

from michel.platforms.base import System


class Windows(System):
    name = "Windows"

    def config_dir(self) -> Path:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")

    def data_dir(self) -> Path:
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
