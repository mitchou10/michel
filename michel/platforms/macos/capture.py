"""Capture d'écran par l'outil de macOS : l'utilisateur choisit ce qu'il montre."""

import ctypes
import shutil
import subprocess
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

from michel.i18n import t
from michel.platforms.macos import objc

_TOOL = "/usr/sbin/screencapture"
MAX_BYTES = 50_000_000
# Voir `linux/capture.py` : image, endroit où elle est gardée, erreur.
Done = Callable[[bytes, str, str], None]


def _allowed() -> bool:
    """Sans l'accord de macOS, l'image ne montrerait que le fond d'écran."""
    screen = objc.framework("CoreGraphics")
    for name in ("CGPreflightScreenCaptureAccess", "CGRequestScreenCaptureAccess"):
        ask = getattr(screen, name)
        ask.restype, ask.argtypes = ctypes.c_bool, []
        if ask():  # la seconde montre la demande de macOS, une seule fois
            return True
    return False


def choose() -> bytes:
    """L'image choisie, ou « » si c'est annulé. Attend : à appeler hors du fil GTK."""
    folder = Path(tempfile.mkdtemp(prefix="michel-"))  # lisible par toi seulement
    try:
        path = folder / "capture.png"
        done = subprocess.run(
            [_TOOL, "-i", "-x", str(path)],
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if not path.exists():
            if done.returncode not in {0, 1}:
                raise OSError(t("le système a refusé la capture"))
            return b""
        if path.stat().st_size > MAX_BYTES:
            raise OSError(t("image trop grande"))
        return path.read_bytes()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def take(done: Done) -> None:
    """Ouvre l'outil de capture du système. À n'appeler qu'à la demande."""
    from gi.repository import GLib

    if not _allowed():
        text = t(
            "macOS demande ton accord : Réglages Système, Confidentialité et sécurité, "
            "Enregistrement de l'écran. Relance ensuite Michel"
        )
        done(b"", "", text)
        return

    def work() -> None:
        try:
            data, error = choose(), ""
        except OSError as problem:
            data, error = b"", problem.strerror or str(problem)
        GLib.idle_add(done, data, "", error)

    threading.Thread(target=work, daemon=True).start()
