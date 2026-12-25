"""Lancer une commande avec PowerShell, et l'arrêter avec tout ce qu'elle a lancé."""

import ctypes
import subprocess
from pathlib import Path

from michel.platforms.windows.api import failure, library

NO_WINDOW = 0x08000000
# Sans la première ligne, les accents arrivent dans l'ancien codage de la console. La
# suite prend les commandes de base à leur place : PowerShell chercherait d'abord dans
# un dossier à toi, où n'importe quel programme peut en déposer d'autres du même nom.
_READY = r"""try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
foreach ($michel in 'Management', 'Security', 'Utility') {
    $michel = "Microsoft.PowerShell.$michel"
    Import-Module "$PSHOME\Modules\$michel\$michel.psd1" -ErrorAction SilentlyContinue
}
Remove-Variable michel
"""


class Job:
    """Groupe de processus : ceux que la commande lance y entrent tout seuls."""

    def __init__(self) -> None:
        self._kernel = library("kernel32")
        self._handle = self._kernel.CreateJobObjectW(None, None)
        if not self._handle:
            raise failure()

    def add(self, process: subprocess.Popen[bytes]) -> None:
        handle = getattr(process, "_handle")  # noqa: B009
        if not self._kernel.AssignProcessToJobObject(self._handle, int(handle)):
            raise failure()

    def stop(self) -> None:
        self._kernel.TerminateJobObject(self._handle, 1)

    def __del__(self) -> None:
        # Fermer le groupe n'arrête rien : un programme ouvert exprès reste ouvert.
        if handle := getattr(self, "_handle", None):
            self._kernel.CloseHandle(handle)


def powershell() -> str:
    """Celui de Windows, à sa place : un autre du même nom ne doit pas être lancé."""
    folder = ctypes.create_unicode_buffer(260)
    if not library("kernel32").GetSystemDirectoryW(folder, len(folder)):
        raise failure()
    return str(Path(folder.value) / "WindowsPowerShell/v1.0/powershell.exe")


def arguments(command: str) -> list[str]:
    # Rien ne contourne ici la protection de PowerShell contre les scripts inconnus.
    return [
        "-NoLogo",
        "-NoProfile",
        "-NonInteractive",
        "-OutputFormat",
        "Text",
        "-Command",
        _READY + command,
    ]


class Command(subprocess.Popen[bytes]):
    """Une commande lancée, avec son groupe."""

    def __init__(self, command: str) -> None:
        self.job = Job()
        super().__init__(
            [powershell(), *arguments(command)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=Path.home(),
            creationflags=NO_WINDOW,
        )
        try:
            self.job.add(self)
        except OSError:
            self.kill()  # sans groupe, elle pourrait laisser des programmes derrière
            self.communicate()
            raise
