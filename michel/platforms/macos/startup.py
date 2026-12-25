"""Lance Michel avec la session, par un LaunchAgent que l'utilisateur peut relire.

Les raccourcis clavier n'ont rien à installer : Michel les écoute tant qu'il tourne.
"""

import plistlib
import sys
from pathlib import Path

from michel.i18n import N

_ID = "io.github.mitchou10.Michel"
_ROOT = Path(__file__).resolve().parents[3]
ABOUT = N("Il attend en arrière-plan, sans fenêtre")


def _agent() -> Path:
    return Path.home() / "Library/LaunchAgents" / f"{_ID}.plist"


def _command() -> dict:
    if getattr(sys, "frozen", False):  # dans l'application, tout est déjà dedans
        return {"ProgramArguments": [sys.executable, "--background"]}
    return {
        "ProgramArguments": [sys.executable, "-m", "michel.app", "--background"],
        "EnvironmentVariables": {"PYTHONPATH": str(_ROOT)},
    }


def _content() -> bytes:
    content = {
        "Label": _ID,
        **_command(),
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }
    return plistlib.dumps(content)


def installed() -> bool:
    """Faux aussi si l'entrée vise un autre Michel, dans un dossier déplacé depuis."""
    try:
        return _agent().read_bytes() == _content()
    except OSError:
        return False


def install() -> None:
    path = _agent()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_content())
    print("Installé. Michel démarrera à la prochaine ouverture de session.")
    print("Ctrl+Option+J ouvre la barre, avec Maj en plus il analyse ta copie.")


def uninstall() -> None:
    _agent().unlink(missing_ok=True)
    print("Démarrage automatique retiré.")
