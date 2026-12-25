"""Lancer une commande avec PowerShell, et l'arrêter avec tout ce qu'elle a lancé."""

import ctypes
import subprocess
from pathlib import Path
from typing import Any

_HANDLE = ctypes.c_void_p
NO_WINDOW = 0x08000000
# Sans cela, les accents arrivent dans l'ancien codage de la console.
_UTF8 = "try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }\n"


def _kernel() -> Any:
    library = getattr(ctypes, "WinDLL", None)
    if library is None:
        raise OSError("Windows")  # simulé sur un autre système, pour les tests
    kernel: Any = library("kernel32", use_last_error=True)
    kernel.GetSystemDirectoryW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint]
    kernel.CreateJobObjectW.argtypes = [_HANDLE, ctypes.c_wchar_p]
    kernel.CreateJobObjectW.restype = _HANDLE
    kernel.AssignProcessToJobObject.argtypes = [_HANDLE, _HANDLE]
    kernel.TerminateJobObject.argtypes = [_HANDLE, ctypes.c_uint]
    kernel.CloseHandle.argtypes = [_HANDLE]
    return kernel


class Job:
    """Groupe de processus : ceux que la commande lance y entrent tout seuls."""

    def __init__(self) -> None:
        self._kernel = _kernel()
        self._handle = self._kernel.CreateJobObjectW(None, None)
        if not self._handle:
            raise OSError("CreateJobObject")

    def add(self, process: subprocess.Popen[bytes]) -> None:
        handle = getattr(process, "_handle")  # noqa: B009
        if not self._kernel.AssignProcessToJobObject(self._handle, int(handle)):
            raise OSError("AssignProcessToJobObject")

    def stop(self) -> None:
        self._kernel.TerminateJobObject(self._handle, 1)

    def __del__(self) -> None:
        # Fermer le groupe n'arrête rien : un programme ouvert exprès reste ouvert.
        if handle := getattr(self, "_handle", None):
            self._kernel.CloseHandle(handle)


def powershell() -> str:
    """Celui de Windows, à sa place : un autre du même nom ne doit pas être lancé."""
    folder = ctypes.create_unicode_buffer(260)
    if not _kernel().GetSystemDirectoryW(folder, len(folder)):
        raise OSError("GetSystemDirectory")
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
        _UTF8 + command,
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
