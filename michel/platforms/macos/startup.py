"""Lance Michel avec la session, par un LaunchAgent que l'utilisateur peut relire.

Pas de raccourci clavier : macOS n'en laisse pas créer un sans une vraie application.
"""

import plistlib
import sys
from pathlib import Path

_ID = "io.github.mitchou10.Michel"
_ROOT = Path(__file__).resolve().parents[3]


def _agent() -> Path:
    return Path.home() / "Library/LaunchAgents" / f"{_ID}.plist"


def install() -> None:
    path = _agent()
    path.parent.mkdir(parents=True, exist_ok=True)
    content = {
        "Label": _ID,
        "ProgramArguments": [sys.executable, "-m", "michel.app", "--background"],
        "EnvironmentVariables": {"PYTHONPATH": str(_ROOT)},
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }
    path.write_bytes(plistlib.dumps(content))
    print("Installé. Michel démarrera à la prochaine ouverture de session.")
    print("Le raccourci clavier n'est pas encore disponible sur macOS.")


def uninstall() -> None:
    _agent().unlink(missing_ok=True)
    print("Démarrage automatique retiré.")
