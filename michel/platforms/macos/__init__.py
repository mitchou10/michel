"""macOS. Personne ne s'en est encore servi sur un vrai Mac."""

import errno
import os
import re
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from michel import rules
from michel.i18n import N, t
from michel.origin import Origin
from michel.platforms.base import Running
from michel.platforms.macos import (
    alerts,
    capture,
    downloads,
    keychain,
    microphone,
    pasteboard,
    player,
    proc,
    shortcuts,
    signatures,
    speaker,
    startup,
    windows,
)
from michel.platforms.posix import Posix
from michel.rules import Finding


class MacOS(Posix):
    name = "macOS"
    rule_sets = Posix.rule_sets | {rules.MACOS}
    reads_files = True
    key_place = N("Gardée dans le Trousseau de macOS, jamais dans un fichier")
    startup = startup
    session_programs = re.compile(
        r"\S*/(?:launchd|WindowServer|loginwindow|Dock|Finder|SystemUIServer"
        r"|ControlCenter|coreaudiod|cfprefsd)(?:\s|$)"
    )

    def config_dir(self) -> Path:
        return Path.home() / "Library/Application Support"

    def data_dir(self) -> Path:
        return Path.home() / "Library/Application Support"

    def origins(self, paths: list[str]) -> dict[str, Origin]:
        return signatures.find(paths)

    def download_address(self, path: Path) -> str:
        return downloads.address(path)

    def open_file(self, path: str) -> int:
        # Plus strict que O_NOFOLLOW : aucun dossier du chemin ne peut être un lien.
        whole = getattr(os, "O_NOFOLLOW_ANY", os.O_NOFOLLOW)
        return os.open(path, os.O_RDONLY | os.O_NONBLOCK | whole)

    def why(self, error: OSError) -> str:
        if error.errno != errno.EPERM:
            return super().why(error)
        return t(
            "macOS refuse l'accès. Pour l'autoriser : Réglages Système, "
            "Confidentialité et sécurité, puis Fichiers et dossiers"
        )

    def pids(self) -> set[int]:
        return proc.pids()

    def processes(self, only: Iterable[int] | None = None) -> list[Running]:
        return proc.processes(only)

    def process_signs(self, command: str, program: str) -> list[Finding]:
        return proc.signs(program)

    def still_running(self, pid: int, started: str) -> bool:
        return proc.still_running(pid, started)

    def own_use(self) -> tuple[int, float, float]:
        return proc.own_use()

    def listen(self, actions: dict[str, Callable[[], object]]) -> None:
        shortcuts.listen(actions)

    @property
    def notifies(self) -> bool:
        return alerts.available()

    def clipboard_board(self) -> Any:
        return pasteboard

    def prepare_alerts(self, refused: Callable[[str], None]) -> None:
        if self.notifies:
            alerts.ask(refused)

    def alerts(self) -> Any:
        return alerts.Alerts() if self.notifies else super().alerts()

    def keep_top(self, width: int, height: int, grown: int) -> None:
        windows.keep_top(width, height, grown)

    def capture(self) -> Any:
        return capture

    @property
    def hears(self) -> bool:
        return microphone.available()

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
        return keychain
