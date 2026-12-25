"""Lance Michel avec la session, par la liste que montre le Gestionnaire des tâches.

Le raccourci clavier n'a rien à installer : Michel l'écoute tant qu'il tourne.
"""

import ntpath
import re
import sys
from pathlib import Path
from typing import Any

from michel.i18n import N

ABOUT = N("Il attend en arrière-plan, sans fenêtre")
_NAME = "Michel"
_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Là où Windows note ce que tu as désactivé dans le Gestionnaire des tâches.
_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
_ROOT = Path(__file__).resolve().parents[3]


def _registry() -> Any:
    try:
        import winreg
    except ImportError as error:  # simulé sur un autre système, pour les tests
        raise OSError("Windows") from error
    return winreg


def program_here() -> tuple[Path, str]:
    """(programme, arguments) qui ouvrent ce Michel."""
    python = Path(sys.executable)
    if getattr(sys, "frozen", False):  # dans l'application, tout est déjà dedans
        return python, ""
    quiet = python.with_name("pythonw.exe")  # sans fenêtre noire
    launch = _ROOT / "packaging" / "windows" / "launch.py"
    return quiet if quiet.exists() else python, f'"{launch}"'


def command() -> str:
    path, arguments = program_here()
    return " ".join(filter(None, (f'"{path}"', arguments, "--background")))


def _read(key: str, name: str) -> Any:
    registry = _registry()
    try:
        with registry.OpenKey(registry.HKEY_CURRENT_USER, key) as opened:
            return registry.QueryValueEx(opened, name)[0]
    except FileNotFoundError:
        return None


def _remove(key: str) -> None:
    registry = _registry()
    try:
        with registry.OpenKey(
            registry.HKEY_CURRENT_USER, key, 0, registry.KEY_SET_VALUE
        ) as opened:
            registry.DeleteValue(opened, _NAME)
    except FileNotFoundError:
        pass


def installed() -> bool:
    """Faux aussi si l'entrée vise un autre Michel, ou si tu l'as désactivée."""
    try:
        if _read(_RUN, _NAME) != command():
            return False
        choice = _read(_APPROVED, _NAME)
    except OSError:
        return False
    return not (isinstance(choice, bytes) and choice and choice[0] & 1)


def install() -> None:
    registry = _registry()
    with registry.CreateKey(registry.HKEY_CURRENT_USER, _RUN) as opened:
        registry.SetValueEx(opened, _NAME, 0, registry.REG_SZ, command())
    _remove(_APPROVED)
    print("Installé. Michel démarrera à la prochaine ouverture de session.")
    print("Ctrl+Alt+J ouvre la barre, avec Maj en plus il analyse ta copie.")


def uninstall() -> None:
    _remove(_RUN)
    _remove(_APPROVED)
    print("Démarrage automatique retiré.")


def program(line: str) -> str:
    """« "C:\\x\\a.exe" -b » -> « c:\\x\\a.exe »."""
    line = ntpath.expandvars(line).strip()
    match = re.match(r'"([^"]+)"|(.+?\.exe)(?=\s|$)|(\S+)', line, re.I)
    return (
        next((part for part in match.groups() if part), "").casefold() if match else ""
    )


def programs() -> dict[str, str]:
    """Programmes lancés avec ta session : chemin -> nom de l'entrée."""
    found: dict[str, str] = {}
    try:
        registry = _registry()
    except OSError:
        return found
    for root in (registry.HKEY_LOCAL_MACHINE, registry.HKEY_CURRENT_USER):
        try:
            with registry.OpenKey(root, _RUN) as opened:
                for index in range(registry.QueryInfoKey(opened)[1]):
                    name, value, _ = registry.EnumValue(opened, index)
                    if isinstance(value, str) and (path := program(value)):
                        found[path] = name
        except OSError:
            continue
    return found
