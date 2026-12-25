"""Installe ou retire le démarrage automatique et les raccourcis clavier."""

import ast
import os
import shlex
import subprocess
from pathlib import Path

from michel.i18n import N
from michel.platforms.linux.place import command, required

_ID = "io.github.mitchou10.Michel"
_SCHEMA = "org.gnome.settings-daemon.plugins.media-keys"
_FOLDER = f"/{_SCHEMA.replace('.', '/')}/custom-keybindings"
# Chemin du raccourci -> (nom, touches, action de Michel).
SHORTCUTS = {
    f"{_FOLDER}/michel/": ("Michel", "<Super>j", "bar"),
    f"{_FOLDER}/michel-copie/": (
        "Michel : analyser la copie",
        "<Super><Shift>j",
        "clipboard",
    ),
}
ABOUT = N("Ajoute aussi Super+J pour la barre, et Super+Maj+J pour ta dernière copie")


def _autostart() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "autostart" / f"{_ID}.desktop"


def _gsettings(*args: str) -> str:
    return subprocess.run(
        ["gsettings", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()


def parse_list(value: str) -> list[str]:
    return ast.literal_eval(value.removeprefix("@as "))


def _set_registered(present: bool) -> None:
    # Les autres raccourcis personnels sont conservés.
    paths = parse_list(_gsettings("get", _SCHEMA, "custom-keybindings"))
    paths = [p for p in paths if p not in SHORTCUTS] + (
        list(SHORTCUTS) if present else []
    )
    _gsettings("set", _SCHEMA, "custom-keybindings", str(paths))


def _entry() -> str:
    return (
        "[Desktop Entry]\nType=Application\nName=Michel\n"
        f"Comment=Assistant de confiance\nExec={command('--background')}\n"
        f"{required()}Icon=security-medium\n"
    )


def installed() -> bool:
    """Faux aussi si l'entrée vise un autre Michel, dans un dossier déplacé depuis."""
    try:
        return _autostart().read_text(encoding="utf-8") == _entry()
    except OSError:
        return False


def install() -> None:
    entry = _autostart()
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(_entry(), encoding="utf-8")
    # Parler au processus en cours est immédiat ; sinon on le démarre.
    for path, (name, binding, action) in SHORTCUTS.items():
        opened = command(f"--{action}")
        line = f"gapplication action {_ID} {action} || exec {opened}"
        key = f"{_SCHEMA}.custom-keybinding:{path}"
        _gsettings("set", key, "name", name)
        _gsettings("set", key, "command", f"sh -c {shlex.quote(line)}")
        _gsettings("set", key, "binding", binding)
    _set_registered(True)
    print("Installé. Super+J ouvre la barre, Super+Maj+J analyse ta dernière copie.")
    print("Michel démarrera avec ta session.")


def uninstall() -> None:
    _autostart().unlink(missing_ok=True)
    _set_registered(False)
    for path in SHORTCUTS:
        _gsettings("reset-recursively", f"{_SCHEMA}.custom-keybinding:{path}")
    print("Démarrage automatique et raccourcis retirés.")
