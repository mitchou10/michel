"""Les voix installées sur la machine, par Speech Dispatcher.

On lui parle par sa prise locale : en argument d'une commande, tous les comptes de la
machine pourraient lire le texte.
"""

import os
import socket
import subprocess
import threading
from pathlib import Path

from michel.i18n import t

_PACKAGES = "speech-dispatcher speech-dispatcher-espeak-ng"
# Ceux qui fabriquent la voix sur place. D'autres peuvent passer par internet.
_LOCAL = {
    "espeak",
    "espeak-ng",
    "espeak-ng-mbrola",
    "espeak-ng-mbrola-generic",
    "espeak-mbrola-generic",
    "festival",
    "flite",
    "kali",
    "openjtalk",
    "pico",
    "piper",
    "piper-generic",
    "rhvoice",
}
_BEGIN, _END, _CANCELED = "701", "702", "703"
_HUSHED = "210"  # l'arrêt est fait : raccrocher avant pourrait le perdre
_PATIENCE = 20  # secondes sans aucune réponse


def _missing() -> OSError:
    names = _PACKAGES
    return OSError(t("aucune voix n'est installée. Paquets à ajouter : {n}", n=names))


def _place() -> str:
    address = os.environ.get("SPEECHD_ADDRESS", "")
    if address.startswith("unix_socket:"):
        return address.removeprefix("unix_socket:")
    folder = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return str(Path(folder) / "speech-dispatcher" / "speechd.sock")


def _connect() -> socket.socket:
    link = socket.socket(socket.AF_UNIX)
    link.settimeout(_PATIENCE)
    try:
        link.connect(_place())
    except OSError:
        link.close()
        raise
    return link


def _open() -> socket.socket:
    try:
        return _connect()
    except OSError:
        pass  # pas encore lancé
    try:
        subprocess.run(
            ["speech-dispatcher", "--spawn"], capture_output=True, timeout=_PATIENCE
        )
        return _connect()
    except (OSError, subprocess.SubprocessError) as error:
        raise _missing() from error


class Speaker:
    """Une lecture. `say` attend la fin, `stop` l'arrête depuis un autre fil."""

    def __init__(self):
        self._link = _open()
        self._lines = self._link.makefile("rb")
        self._stopped = False
        self._writing = threading.Lock()  # un arrêt ne doit pas finir dans le texte

    def __enter__(self):
        try:
            self._ask(f"SET SELF CLIENT_NAME {os.getuid()}:Michel:voix")
            self._choose_module()
        except OSError:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_error) -> None:
        self._lines.close()
        self._link.close()

    def _line(self) -> str:
        line = self._lines.readline(100_000).decode("utf-8", "replace")
        if not line:
            raise OSError(t("le programme de voix s'est arrêté"))
        return line.rstrip("\r\n")

    def _ask(self, order: str) -> list[str]:
        self._link.sendall(" ".join(order.split("\r\n")).encode() + b"\r\n")
        found = []
        while True:
            line = self._line()
            if line.startswith("7"):  # une nouvelle de la lecture, pas une réponse
                continue
            if line[3:4] == "-":
                found.append(line[4:])
                continue
            if not line.startswith("2"):
                raise OSError(t("le programme de voix refuse : {why}", why=line[4:]))
            return found

    def _choose_module(self) -> None:
        installed = self._ask("LIST OUTPUT_MODULES")
        usual = self._ask("GET OUTPUT_MODULE")
        local = [name for name in [*usual, *installed] if name in _LOCAL]
        if not local:
            raise _missing()
        self._ask(f"SET SELF OUTPUT_MODULE {local[0]}")

    def voices(self, language: str) -> list[str]:
        """Celles de cette langue, sans les variantes, bien trop nombreuses."""
        found = []
        for line in self._ask(f"LIST SYNTHESIS_VOICES {language} none"):
            name, _, rest = line.partition("\t")
            code, _, variant = rest.partition("\t")
            same = code.casefold().split("-")[0] == language
            if same and variant in {"", "none"}:
                found.append(name)
        return found

    def say(self, text: str, language: str, voice: str, speed: float) -> None:
        self._ask("SET SELF NOTIFICATION ALL ON")
        self._ask(f"SET SELF LANGUAGE {language}")
        if voice in self.voices(language):
            self._ask(f"SET SELF SYNTHESIS_VOICE {voice}")
        pace = (speed - 1) * (100 if speed > 1 else 200)
        self._ask(f"SET SELF RATE {round(max(-100, min(100, pace)))}")
        lines = [f".{x}" if x.startswith(".") else x for x in text.splitlines()]
        with self._writing:
            if self._stopped:
                return
            self._ask("SPEAK")
            self._link.sendall("\r\n".join([*lines, ".", ""]).encode())
        while True:
            line = self._line()
            if line[:1] in "345":
                why = line[4:]
                raise OSError(t("le programme de voix refuse : {why}", why=why))
            if line.startswith(f"{_BEGIN} "):
                self._link.settimeout(None)  # un long texte prend son temps
            elif line.startswith((f"{_END} ", f"{_CANCELED} ", f"{_HUSHED} ")):
                return

    def stop(self) -> None:
        with self._writing:
            self._stopped = True
            try:
                self._link.sendall(b"CANCEL SELF\r\n")
            except OSError:
                pass  # déjà finie
