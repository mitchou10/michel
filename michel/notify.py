"""Rendu notification GNOME."""

import html
import shutil
import subprocess

from michel.models import Event
from michel.render import clean


def message(event: Event) -> tuple[str, str]:
    title = f"Michel : {event.kind} {event.level} ({event.trust}/100)"
    reason = event.reasons[0] if event.reasons else ""
    body = f"{html.escape(clean(reason))}\nDétails : michel show {event.id}"
    return title, body.strip()


def notify(event: Event) -> bool:
    """Affiche l'alerte. Rien pour un élément jugé légitime."""
    if event.trust >= 70 or not shutil.which("notify-send"):
        return False
    urgency = "critical" if event.trust < 35 else "normal"
    result = subprocess.run(
        [
            "notify-send",
            "--app-name=Michel",
            f"--urgency={urgency}",
            "--icon=security-medium",
            *message(event),
        ],
        check=False,
        timeout=5,
    )
    return result.returncode == 0
