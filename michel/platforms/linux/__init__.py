"""Linux, et d'abord Ubuntu avec GNOME."""

import os
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from michel import rules
from michel.origin import Origin
from michel.platforms.base import Running
from michel.platforms.linux import downloads, launcher, packages, proc, startup
from michel.platforms.posix import Posix
from michel.rules import Finding


class Linux(Posix):
    name = "Linux"
    tried = True
    rule_sets = Posix.rule_sets | {rules.LINUX}
    reads_files = True
    launcher = launcher
    startup = startup
    session_programs = re.compile(
        r"\S*(?:gnome-shell|gnome-session\S*|systemd|dbus-daemon|dbus-broker\S*|Xwayland"
        r"|gnome-keyring-daemon|pipewire|wireplumber)(?:\s|$)"
    )

    def config_dir(self) -> Path:
        return Path(os.environ.get("XDG_CONFIG_HOME") or super().config_dir())

    def data_dir(self) -> Path:
        return Path(os.environ.get("XDG_DATA_HOME") or super().data_dir())

    def origins(self, paths: list[str]) -> dict[str, Origin]:
        return packages.find(paths)

    def download_address(self, path: Path) -> str:
        return downloads.address(path)

    def pids(self) -> set[int]:
        return proc.pids()

    def processes(self, only: Iterable[int] | None = None) -> list[Running]:
        return proc.processes(only)

    def process_signs(self, command: str, program: str) -> list[Finding]:
        return proc.signs(command, program)

    def still_running(self, pid: int, started: str) -> bool:
        return proc.still_running(pid, started)

    def own_use(self) -> tuple[int, float, float]:
        return proc.own_use()

    def capture(self) -> Any:
        from michel.platforms.linux import capture

        return capture

    @property
    def hears(self) -> bool:
        return True

    def microphone(self) -> Any:
        from michel.platforms.linux.microphone import Microphone

        return Microphone

    @property
    def speaks(self) -> bool:
        return True

    def speaker(self) -> Any:
        from michel.platforms.linux.speaker import Speaker

        return Speaker()

    def player(self) -> Any:
        from michel.platforms.linux.player import Player

        return Player()

    def clipboard_display(self) -> Any:
        """Sous Wayland, seule la fenêtre active peut lire le presse-papier. GNOME le
        partage aussi avec les programmes X11, sans cette limite : on passe par là.
        """
        from gi.repository import Gdk

        name = os.environ.get("DISPLAY")
        return Gdk.Display.open(name) if name else None

    @property
    def notifies(self) -> bool:
        return True

    def alerts(self) -> Any:
        from michel.platforms.linux import alerts

        return alerts.Alerts()

    def keyring(self) -> Any:
        # Importé ici : la bibliothèque GTK du trousseau manque pendant les tests.
        from michel.platforms.linux import keyring

        return keyring
