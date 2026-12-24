"""Ce que Linux et macOS ont en commun."""

import os
import signal
import subprocess
from pathlib import Path

from michel.platforms.base import System


class Posix(System):
    posix_shell = True
    quarantines = True

    def open_file(self, path: str) -> int:
        # O_NONBLOCK : ne reste pas bloqué si un tube a pris la place du fichier.
        return os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)

    def start(self, command: str) -> subprocess.Popen[bytes]:
        return subprocess.Popen(
            ["bash", "-c", command],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=Path.home(),
            start_new_session=True,
        )

    def kill(self, process: subprocess.Popen[bytes]) -> None:
        os.killpg(process.pid, signal.SIGKILL)

    def stop(self, pid: int) -> None:
        os.kill(pid, signal.SIGTERM)
