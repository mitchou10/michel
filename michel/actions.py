"""Actions sur le système, et l'autorisation sans laquelle aucune ne s'exécute.

`Gate.execute` est le seul point d'entrée. Une autorisation vaut pour une action
précise, sur une cible précise, et ne sert qu'une fois.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from michel.i18n import N, t
from michel.models import Event
from michel.processes import PROC, stat_fields
from michel.render import clean
from michel.rules import digest

TIMEOUT = 300
_LABELS = {
    "run": N("Exécuter"),
    "quarantine": N("Mettre en quarantaine"),
    "restore": N("Restaurer"),
    "clear-clipboard": N("Vider le presse-papier"),
    "kill": N("Arrêter"),
}
_SESSION = re.compile(
    r"\S*(?:gnome-shell|gnome-session\S*|systemd|dbus-daemon|dbus-broker\S*|Xwayland"
    r"|gnome-keyring-daemon|pipewire|wireplumber)(?:\s|$)"
)
# Seules actions pour lesquelles un accord peut valoir pour toute la session.
REMEMBERABLE = {"quarantine", "clear-clipboard"}


class ActionError(Exception):
    pass


@dataclass(frozen=True)
class Action:
    name: str
    event: Event

    @property
    def label(self) -> str:
        return t(_LABELS[self.name])

    @property
    def risky(self) -> bool:
        """Demande une confirmation renforcée."""
        event = self.event
        # Un avis favorable du LLM ne dispense jamais de cette confirmation.
        trust = min(event.trust, event.rules_trust or event.trust)
        return self.name == "kill" or (self.name in {"run", "restore"} and trust < 70)

    @property
    def warning(self) -> str:
        if self.name != "kill":
            return t(self.event.reasons[0])
        if _SESSION.match(self.event.subject):
            return t("ta session en dépend, elle peut se fermer aussitôt")
        return t("le travail non enregistré dans ce programme sera perdu")


def actions_for(event: Event) -> list[Action]:
    if event.quarantined:
        names = ["restore"]
    else:
        names = {
            "commande": ["run"],
            "fichier": ["quarantine"],
            "presse-papier": ["clear-clipboard"],
            "processus": ["kill"] if event.pid else [],
        }.get(event.kind, [])
    return [Action(name, event) for name in names]


class Gate:
    def __init__(self, data_dir: Path, clear_clipboard: Callable[[str], None]):
        self.folder = data_dir / "quarantine"
        self._clear_clipboard = clear_clipboard
        self._granted: list[Action] = []
        self._session: set[str] = set()

    def grant(self, action: Action, remember: bool = False) -> None:
        """À n'appeler qu'en réponse à un accord explicite de l'utilisateur."""
        self._granted.append(action)
        if remember and action.name in REMEMBERABLE:
            self._session.add(action.name)

    def allowed(self, action: Action) -> bool:
        return action in self._granted or action.name in self._session

    def execute(self, action: Action) -> tuple[str, Event]:
        """Renvoie le compte rendu et l'événement à jour."""
        if not self.allowed(action):
            raise ActionError(t("action non autorisée"))
        if action in self._granted:
            self._granted.remove(action)
        event = action.event
        if action.name == "run":
            return _run(event.subject), event
        if action.name == "quarantine":
            return self._quarantine(event)
        if action.name == "restore":
            return self._restore(event)
        if action.name == "kill":
            return _kill(event), event
        self._clear_clipboard(event.subject)
        return t("Presse-papier vidé."), event

    def quarantined(self) -> list[Event]:
        """Fichiers mis en quarantaine lors de sessions précédentes."""
        events = []
        for note in sorted(self.folder.glob("*.json")):
            try:
                data = json.loads(note.read_text())
                data["reasons"] = tuple(data["reasons"])
                events.append(Event(**data))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return events

    def _quarantine(self, event: Event) -> tuple[str, Event]:
        source = Path(event.subject)
        try:
            if source.is_symlink() or digest(source) != event.digest:
                raise ActionError(t("le fichier a changé depuis l'analyse, relance-la"))
            self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            target = self.folder / event.digest
            if target.exists():
                raise ActionError(t("un fichier identique est déjà en quarantaine"))
            moved = replace(event, quarantined=str(target), spent=None)
            # La note d'abord : le fichier reste restaurable même après un arrêt.
            target.with_suffix(".json").write_text(json.dumps(vars(moved)))
            shutil.move(source, target)
            target.chmod(0o400)
        except OSError as error:
            raise ActionError(
                t("quarantaine impossible : {error}", error=error)
            ) from error
        return t("Fichier mis en quarantaine."), moved

    def _restore(self, event: Event) -> tuple[str, Event]:
        source, destination = Path(event.quarantined), Path(event.subject)
        if destination.exists() or destination.is_symlink():
            raise ActionError(t("{path} existe déjà", path=destination))
        try:
            shutil.move(source, destination)
            destination.chmod(0o600)  # jamais exécutable après restauration
            source.with_suffix(".json").unlink(missing_ok=True)
        except OSError as error:
            raise ActionError(
                t("restauration impossible : {error}", error=error)
            ) from error
        return t("Fichier restauré, sans droit d'exécution."), replace(
            event, quarantined=""
        )


def _running(event: Event) -> bool:
    try:
        fields = stat_fields(PROC / str(event.pid))
        # Z : terminé, en attente d'être ramassé par son parent.
        return fields[19] == event.started and fields[0] != "Z"
    except (OSError, IndexError):
        return False


def _kill(event: Event) -> str:
    """Demande au processus de se fermer, comme le ferait `kill`."""
    if event.pid <= 1 or not _running(event):
        raise ActionError(t("ce processus est déjà terminé"))
    try:
        os.kill(event.pid, signal.SIGTERM)
    except OSError as error:
        raise ActionError(
            t("arrêt impossible : {error}", error=error.strerror)
        ) from error
    for _ in range(60):
        if not _running(event):
            return t("Processus arrêté.")
        time.sleep(0.05)
    return t("Arrêt demandé, mais le processus tourne encore.")


def _run(command: str) -> str:
    if clean(command) != command:
        raise ActionError(t("la commande contient des caractères invisibles"))
    try:
        process = subprocess.Popen(
            ["bash", "-c", command],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=Path.home(),
            start_new_session=True,
        )
    except (OSError, ValueError) as error:
        raise ActionError(str(error)) from error
    try:
        output, _ = process.communicate(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise ActionError(t("commande arrêtée après {n} secondes", n=TIMEOUT)) from None
    text = output.decode(errors="replace")[-20_000:].strip()
    done = t("Terminé (code {code}).", code=process.returncode)
    return f"{done}\n{text}".strip()
