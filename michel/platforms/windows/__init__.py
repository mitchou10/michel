"""Windows : ce que Michel sait y faire."""

import os
import subprocess
from pathlib import Path

from michel.i18n import N
from michel.origin import Origin
from michel.platforms.base import System
from michel.platforms.windows import commands, resolve, signatures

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
    shell = "PowerShell"
    key_place = N("Pas encore de trousseau sur ce système : aucune clé n'est gardée")

    def config_dir(self) -> Path:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")

    def data_dir(self) -> Path:
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")

    def origins(self, paths: list[str]) -> dict[str, Origin]:
        return signatures.find(paths)

    def command_origin(self, command: str) -> Origin:
        return resolve.of_command(command)

    def download_address(self, path: Path) -> str:
        try:
            with open(f"{path}:Zone.Identifier", "rb") as file:
                return address(file.read(MAX_NOTE).decode(errors="replace"))
        except (OSError, ValueError):
            return ""

    def start(self, command: str) -> subprocess.Popen[bytes]:
        return commands.Command(command)

    def kill(self, process: subprocess.Popen[bytes]) -> None:
        if isinstance(process, commands.Command):
            process.job.stop()
