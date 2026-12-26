"""Actions sur le système, et l'autorisation sans laquelle aucune ne s'exécute.

`Gate.execute` est le seul point d'entrée. Une autorisation vaut pour une action
précise, sur une cible précise, et ne sert qu'une fois.
"""

import json
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from michel import journal
from michel.i18n import N, t
from michel.models import Event
from michel.platforms import system
from michel.platforms.base import Unsupported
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
# Seules actions pour lesquelles un accord peut valoir pour toute la session.
REMEMBERABLE = {"quarantine", "clear-clipboard"}


class ActionError(Exception):
    pass


class Suspicious(ActionError):
    """Un refus qui mérite un regard dans le journal."""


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
        if system().session_programs.match(self.event.subject):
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
        self._untraced: list[Action] = []

    def grant(
        self, action: Action, remember: bool = False, untraced: bool = False
    ) -> None:
        """À n'appeler qu'en réponse à un accord explicite de l'utilisateur.

        `untraced` : il sait que le journal ne peut pas s'écrire, et accepte quand même.
        """
        self._granted.append(action)
        if untraced:
            self._untraced.append(action)
        if remember and action.name in REMEMBERABLE:
            self._session.add(action.name)

    def allowed(self, action: Action) -> bool:
        if action in self._granted:
            return True
        # Sans trace possible, un accord donné d'avance ne suffit plus.
        return action.name in self._session and journal.ready()

    def execute(self, action: Action) -> tuple[str, Event]:
        """Renvoie le compte rendu et l'événement à jour."""
        facts = {"action": action.name, "item": action.event.id}
        if not self.allowed(action):
            journal.write(
                "action",
                "blocked",
                security=True,
                **{**journal.about(action.event), **facts},
            )
            raise ActionError(t("action non autorisée"))
        self._trace(action, facts)
        start = time.monotonic()
        problem, message = "", ""
        security = False
        try:
            message, event = self._execute(action)
            return message, event
        except Unsupported as error:
            problem = str(error)
            raise ActionError(problem) from error
        except Exception as error:
            problem = str(error) or type(error).__name__
            security = isinstance(error, Suspicious)
            raise
        finally:
            first, _, output = message.partition("\n")
            private = {"content": output} if output else {}
            journal.write(
                "action",
                "failed" if problem else "done",
                security=security,
                result=problem or first,
                seconds=round(time.monotonic() - start, 2),
                **facts,
                **private,
            )

    def _trace(self, action: Action, facts: dict) -> None:
        """Note l'action avant de la faire. Sans trace, il faut un accord qui le dit."""
        accord = "once" if action in self._granted else "session"
        about = {**journal.about(action.event), **facts, "allowed": accord}
        warned = action in self._untraced
        if warned:
            self._untraced.remove(action)
        if journal.write("action", "started", **about) or warned:
            return
        if action in self._granted:
            self._granted.remove(action)
        raise ActionError(
            t(
                "le journal ne peut pas s'écrire ({why}) : rien n'a été fait, "
                "recommence pour décider",
                why=journal.problem(),
            )
        )

    def _execute(self, action: Action) -> tuple[str, Event]:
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
                data = json.loads(note.read_text(encoding="utf-8"))
                data["reasons"] = tuple(data["reasons"])
                events.append(Event(**data))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return events

    def _quarantine(self, event: Event) -> tuple[str, Event]:
        if not system().quarantines:
            raise system().missing
        source = Path(event.subject)
        try:
            if source.is_symlink() or digest(source) != event.digest:
                raise Suspicious(t("le fichier a changé depuis l'analyse, relance-la"))
            self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            target = self.folder / event.digest
            if target.exists():
                raise ActionError(t("un fichier identique est déjà en quarantaine"))
            moved = replace(event, quarantined=str(target), spent=None)
            # La note d'abord : le fichier reste restaurable même après un arrêt.
            target.with_suffix(".json").write_text(
                json.dumps(vars(moved)), encoding="utf-8"
            )
            try:
                system().isolate(source, target)
            except OSError:
                if not target.exists():  # rien n'est parti : la note mentirait
                    target.with_suffix(".json").unlink(missing_ok=True)
                raise
        except OSError as error:
            raise ActionError(
                t("quarantaine impossible : {error}", error=system().why(error))
            ) from error
        return t("Fichier mis en quarantaine."), moved

    def _restore(self, event: Event) -> tuple[str, Event]:
        source, destination = Path(event.quarantined), Path(event.subject)
        if destination.exists() or destination.is_symlink():
            raise ActionError(t("{path} existe déjà", path=destination))
        try:
            done = system().release(source, destination)
            source.with_suffix(".json").unlink(missing_ok=True)
        except OSError as error:
            raise ActionError(
                t("restauration impossible : {error}", error=system().why(error))
            ) from error
        return done, replace(event, quarantined="")


def _kill(event: Event) -> str:
    """Demande au processus de se fermer, comme le ferait `kill`."""
    if event.pid <= 1 or not system().still_running(event.pid, event.started):
        raise ActionError(t("ce processus est déjà terminé"))
    try:
        system().stop(event.pid)
    except OSError as error:
        raise ActionError(
            t("arrêt impossible : {error}", error=error.strerror)
        ) from error
    for _ in range(60):
        if not system().still_running(event.pid, event.started):
            return t("Processus arrêté.")
        time.sleep(0.05)
    return t("Arrêt demandé, mais le processus tourne encore.")


def _run(command: str) -> str:
    if clean(command) != command:
        raise Suspicious(t("la commande contient des caractères invisibles"))
    try:
        process = system().start(command)
    except (OSError, ValueError) as error:
        raise ActionError(str(error)) from error
    try:
        output, _ = process.communicate(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        system().kill(process)
        process.communicate()
        raise ActionError(t("commande arrêtée après {n} secondes", n=TIMEOUT)) from None
    # Windows finit ses lignes par « \r\n » : le « \r » s'afficherait comme un « � ».
    text = output.decode(errors="replace").replace("\r\n", "\n")[-20_000:].strip()
    done = t("Terminé (code {code}).", code=process.returncode)
    return f"{done}\n{text}".strip()
