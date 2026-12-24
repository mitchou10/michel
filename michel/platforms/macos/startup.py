"""Lance Michel avec la session, par un LaunchAgent que l'utilisateur peut relire.

Les raccourcis clavier n'ont rien à installer : Michel les écoute tant qu'il tourne.
"""

import plistlib
import sys
from pathlib import Path

_ID = "io.github.mitchou10.Michel"
_ROOT = Path(__file__).resolve().parents[3]


def _agent() -> Path:
    return Path.home() / "Library/LaunchAgents" / f"{_ID}.plist"


def _command() -> dict:
    if getattr(sys, "frozen", False):  # dans l'application, tout est déjà dedans
        return {"ProgramArguments": [sys.executable, "--background"]}
    return {
        "ProgramArguments": [sys.executable, "-m", "michel.app", "--background"],
        "EnvironmentVariables": {"PYTHONPATH": str(_ROOT)},
    }


def install() -> None:
    path = _agent()
    path.parent.mkdir(parents=True, exist_ok=True)
    content = {
        "Label": _ID,
        **_command(),
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }
    path.write_bytes(plistlib.dumps(content))
    print("Installé. Michel démarrera à la prochaine ouverture de session.")
    print("Ctrl+Option+J ouvre la barre, avec Maj en plus il analyse ta copie.")


def uninstall() -> None:
    _agent().unlink(missing_ok=True)
    print("Démarrage automatique retiré.")
