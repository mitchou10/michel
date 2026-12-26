"""Windows. Personne ne s'en est encore servi sur un vrai PC."""

import os
import re
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from michel.i18n import N, t
from michel.origin import Origin
from michel.platforms.base import Running, System
from michel.platforms.windows import (
    alerts,
    commands,
    copied,
    files,
    launcher,
    microphone,
    player,
    proc,
    resolve,
    shortcuts,
    signatures,
    speaker,
    startup,
    vault,
)
from michel.rules import Finding

_IN_USE = {32, 33}  # le fichier est ouvert par un autre programme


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
    quarantines = True
    reads_files = True
    key_place = N(
        "Gardée dans le Gestionnaire d'identification de Windows, "
        "jamais dans un fichier"
    )
    launcher = launcher
    startup = startup
    session_programs = re.compile(
        r"(?:.*\\)?(?:explorer|csrss|dwm|lsass|services|sihost|smss|svchost|wininit"
        r"|winlogon)(?:\.exe)?(?:\s|$)",
        re.I,
    )

    def config_dir(self) -> Path:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")

    def data_dir(self) -> Path:
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")

    def origins(self, paths: list[str]) -> dict[str, Origin]:
        return signatures.find(paths)

    def command_origin(self, command: str) -> Origin:
        return resolve.of_command(command)

    def download_address(self, path: Path) -> str:
        return address(files.note(path).decode(errors="replace"))

    def complete(self, path: str) -> bool:
        return files.complete(path)

    def open_file(self, path: str) -> int:
        return files.open_file(path)

    def isolate(self, source: Path, target: Path) -> None:
        files.isolate(source, target)

    def release(self, source: Path, destination: Path) -> str:
        files.release(source, destination)
        return t("Fichier restauré. Windows te préviendra avant de le lancer.")

    def why(self, error: OSError) -> str:
        if getattr(error, "winerror", None) in _IN_USE:
            return t("un programme s'en sert encore : ferme-le, puis réessaie")
        return super().why(error)

    def start(self, command: str) -> subprocess.Popen[bytes]:
        return commands.Command(command)

    def kill(self, process: subprocess.Popen[bytes]) -> None:
        if isinstance(process, commands.Command):
            process.job.stop()

    def pids(self) -> set[int]:
        return proc.pids()

    def processes(self, only: Iterable[int] | None = None) -> list[Running]:
        return proc.processes(only)

    def process_signs(self, command: str, program: str) -> list[Finding]:
        return proc.signs(program)

    def still_running(self, pid: int, started: str) -> bool:
        return proc.still_running(pid, started)

    def stop(self, pid: int) -> None:
        proc.stop(pid)

    def own_use(self) -> tuple[int, float, float]:
        return proc.own_use()

    def listen(self, actions: dict[str, Callable[[], object]]) -> None:
        shortcuts.listen(actions)

    def clipboard_display(self) -> Any:
        from gi.repository import Gdk

        return Gdk.Display.get_default()  # Windows prévient de toutes les copies

    def copied_image(self) -> bytes:
        return copied.image()

    @property
    def notifies(self) -> bool:
        return True

    def alerts(self) -> Any:
        return alerts.Alerts()

    def capture(self) -> Any:
        from michel.platforms.windows import capture

        return capture

    @property
    def hears(self) -> bool:
        return True

    def microphone(self) -> Any:
        return microphone.Microphone

    @property
    def speaks(self) -> bool:
        return True

    def speaker(self) -> Any:
        return speaker.Speaker()

    def player(self) -> Any:
        return player.Player()

    def keyring(self) -> Any:
        return vault
