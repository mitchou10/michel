"""Ce que Linux et macOS ont en commun."""

import os
import shutil
import signal
import stat
import subprocess
from pathlib import Path

from michel.i18n import t
from michel.platforms.base import System


def protected(path: Path) -> bool:
    """Seul l'administrateur peut modifier ce fichier et les dossiers qui y mènent."""
    for part in (path, *path.parents):
        info = part.lstat()
        shared = info.st_mode & stat.S_IWOTH or (
            info.st_mode & stat.S_IWGRP and info.st_gid != 0
        )
        if info.st_uid != 0 or shared:
            return False
    return True


class Posix(System):
    posix_shell = True
    quarantines = True

    def open_file(self, path: str) -> int:
        # O_NONBLOCK : ne reste pas bloqué si un tube a pris la place du fichier.
        return os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)

    def isolate(self, source: Path, target: Path) -> None:
        shutil.move(source, target)
        target.chmod(0o400)

    def release(self, source: Path, destination: Path) -> str:
        shutil.move(source, destination)
        destination.chmod(0o600)  # jamais exécutable après restauration
        return t("Fichier restauré, sans droit d'exécution.")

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
