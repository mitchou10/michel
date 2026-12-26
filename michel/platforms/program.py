"""Ce que macOS et Windows partagent pour parler."""

import os
import subprocess
import threading
import wave
from io import BytesIO

from michel.i18n import t


class Program:
    """Une lecture. `run` attend la fin, `stop` l'arrête depuis un autre fil."""

    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None
        self._stopped = False
        self._starting = threading.Lock()

    def __enter__(self):
        return self

    def __exit__(self, *_error) -> None:
        self.stop()

    def run(
        self, line: list[str], given: bytes = b"", asked: str = "", flags: int = 0
    ) -> int:
        """Renvoie le code de fin, 0 si on l'a arrêté.

        `given` est lu par le programme, `asked` lui arrive par `MICHEL_ASK`.
        """
        with self._starting:
            if self._stopped:
                return 0
            process = self._process = subprocess.Popen(
                line,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={**os.environ, "MICHEL_ASK": asked},
                creationflags=flags,
            )
        process.communicate(given)
        return 0 if self._stopped else process.returncode

    def stop(self) -> None:
        with self._starting:
            self._stopped = True
            if self._process and self._process.poll() is None:
                self._process.kill()


def seconds(sound: bytes) -> float:
    """Durée d'un son au format WAV."""
    try:
        with wave.open(BytesIO(sound)) as opened:
            return opened.getnframes() / opened.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError) as error:
        raise OSError(t("je n'arrive pas à jouer ce son")) from error
