"""Installe ou retire le démarrage automatique et le raccourci Super+J."""

import ast
import os
import shlex
import subprocess
import sys
from pathlib import Path

SHORTCUT = "<Super>j"
_ID = "io.github.mitchou10.Michel"
_SCHEMA = "org.gnome.settings-daemon.plugins.media-keys"
_PATH = f"/{_SCHEMA.replace('.', '/')}/custom-keybindings/michel/"
_ROOT = Path(__file__).resolve().parent.parent


def _launch(option: str) -> str:
    root = shlex.quote(f"PYTHONPATH={_ROOT}")
    return f"env {root} GSK_RENDERER=cairo /usr/bin/python3 -m michel.app {option}"


def _autostart() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "autostart" / f"{_ID}.desktop"


def _gsettings(*args: str) -> str:
    return subprocess.run(
        ["gsettings", *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def parse_list(value: str) -> list[str]:
    return ast.literal_eval(value.removeprefix("@as "))


def _set_registered(present: bool) -> None:
    # Les autres raccourcis personnels sont conservés.
    paths = parse_list(_gsettings("get", _SCHEMA, "custom-keybindings"))
    paths = [p for p in paths if p != _PATH] + ([_PATH] if present else [])
    _gsettings("set", _SCHEMA, "custom-keybindings", str(paths))


def install() -> None:
    entry = _autostart()
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(
        "[Desktop Entry]\nType=Application\nName=Michel\n"
        f"Comment=Assistant de confiance\nExec={_launch('--background')}\n"
        "Icon=security-medium\n"
    )
    # Parler au processus en cours est immédiat ; sinon on le démarre.
    command = f"gapplication action {_ID} bar || exec {_launch('--bar')}"
    key = f"{_SCHEMA}.custom-keybinding:{_PATH}"
    _gsettings("set", key, "name", "Michel")
    _gsettings("set", key, "command", f"sh -c {shlex.quote(command)}")
    _gsettings("set", key, "binding", SHORTCUT)
    _set_registered(True)
    print("Installé. Super+J ouvre la barre ; Michel démarrera avec ta session.")


def uninstall() -> None:
    _autostart().unlink(missing_ok=True)
    _set_registered(False)
    _gsettings("reset-recursively", f"{_SCHEMA}.custom-keybinding:{_PATH}")
    print("Démarrage automatique et raccourci retirés.")


if __name__ == "__main__":
    uninstall() if "--remove" in sys.argv else install()
