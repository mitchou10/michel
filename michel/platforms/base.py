"""Interface commune à tous les systèmes. Par défaut, rien n'est disponible."""

import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from michel import rules
from michel.activity import Activity
from michel.i18n import N, t
from michel.models import Alert
from michel.origin import Origin
from michel.rules import Finding


class Unsupported(Exception):
    """Ce système ne sait pas encore le faire."""


@dataclass(frozen=True)
class Running:
    """Un processus, tel que le système le décrit. Il n'est pas encore noté."""

    pid: int
    name: str
    user: str
    parent: str
    argv: tuple[str, ...]
    program: str  # vide si le système ne nous laisse pas le lire
    memory: int  # octets
    cpu: float  # pourcentage moyen depuis le démarrage
    age: float  # secondes
    started: str  # avec le numéro, désigne ce processus et aucun autre
    mine: bool  # lancé par l'utilisateur, qui peut donc l'arrêter
    origin: Origin
    script: str | None  # voir `origin.script`
    activity: Activity


SOUND_RATE = 16_000  # par seconde, ce qu'attendent les modèles de reconnaissance
SOUND_LIMIT = 65 * SOUND_RATE * 2  # octets : au cas où personne n'arrêterait le micro

AI_KEY = "api-key"
VOICE_KEY = "voice-key"
SPEECH_KEY = "speech-key"
# Le nom affiché par le trousseau du système.
KEY_LABELS = {
    AI_KEY: "Clé API de Michel",
    VOICE_KEY: "Clé de reconnaissance vocale de Michel",
    SPEECH_KEY: "Clé de lecture à voix haute de Michel",
}


def key_label(name: str) -> str:
    """`name` est un usage, suivi en général de « @ » et du serveur de la clé."""
    role, _, server = name.partition("@")
    return f"{KEY_LABELS[role]} ({server})" if server else KEY_LABELS[role]


class NoKeyring:
    """Pas de trousseau : aucune clé n'est lue, et surtout aucune n'est écrite."""

    def __init__(self, missing: Unsupported):
        self._missing = missing

    def get(self, name: str = AI_KEY) -> str:
        return ""

    def store(self, key: str, name: str = AI_KEY) -> None:
        raise self._missing

    def delete(self, name: str = AI_KEY) -> None:
        raise self._missing


class NoAlerts:
    """Aucune notification : l'alerte reste au moins dans le journal."""

    def send(self, alert: Alert, on_open: Callable[[str], None]) -> None:
        print(alert.title, file=sys.stderr)


class System:
    name = N("ce système")
    tried = False  # quelqu'un s'en est servi sur une vraie machine
    # Le langage des commandes : sans lui, Michel ne sait pas quel programme est lancé.
    posix_shell = False
    shell = "bash"  # son nom, pour l'IA qui propose des commandes
    rule_sets = frozenset({rules.SHARED, rules.SHELL, rules.WINDOWS})
    session_programs = re.compile(r"(?!)")  # les arrêter ferme la session
    quarantines = False  # sait empêcher l'exécution d'un fichier isolé
    reads_files = False  # ses emplacements secrets sont connus de `reading`
    key_place = N("Gardée dans le trousseau GNOME, jamais dans un fichier")
    launcher: Any = None  # modules facultatifs
    startup: Any = None

    @property
    def warning(self) -> str:
        """À montrer tant que Michel n'a pas été essayé pour de vrai sur ce système."""
        if self.tried:
            return ""
        return t(
            "Michel n'a pas encore été essayé sur {system} : "
            "ne te fie pas à ses réponses.",
            system=t(self.name),
        )

    @property
    def missing(self) -> Unsupported:
        name = t(self.name)
        return Unsupported(t("pas encore disponible sur {system}", system=name))

    @property
    def unverified(self) -> Origin:
        """L'origine de ce que ce système ne sait pas vérifier : jamais un bon score."""
        name = t(self.name)
        reason = t("vérification pas encore disponible sur {system}", system=name)
        return Origin("unknown", reason)

    # Dossiers

    def config_dir(self) -> Path:
        return Path.home() / ".config"

    def data_dir(self) -> Path:
        return Path.home() / ".local/share"

    # Programmes et fichiers

    def origins(self, paths: list[str]) -> dict[str, Origin]:
        """Origine de chaque fichier. Sans preuve, elle est toujours inconnue."""
        return dict.fromkeys(paths, self.unverified)

    def command_origin(self, command: str) -> Origin:
        """Origine la moins sûre parmi les programmes que lancerait la commande."""
        return self.unverified

    def download_address(self, path: Path) -> str:
        """Adresse notée par le navigateur, ou « » si elle est inconnue."""
        return ""

    def complete(self, path: str) -> bool:
        """Ce chemin désigne-t-il un seul endroit, sur cette machine ?"""
        return path.startswith("/")

    def open_file(self, path: str) -> int:
        """Ouvre en lecture, sans suivre un lien ni attendre un tube."""
        raise self.missing

    def isolate(self, source: Path, target: Path) -> None:
        """Déplace un fichier là où il ne peut plus servir par accident."""
        raise self.missing

    def release(self, source: Path, destination: Path) -> str:
        """Le remet en place, et dit dans quel état."""
        raise self.missing

    def why(self, error: OSError) -> str:
        """Pourquoi le système a refusé, et quoi faire s'il le sait."""
        return error.strerror or str(error)

    # Commandes

    def start(self, command: str) -> subprocess.Popen[bytes]:
        """À n'appeler que depuis `Gate`, après un accord."""
        raise self.missing

    def kill(self, process: subprocess.Popen[bytes]) -> None:
        """Arrête une commande trop longue, et tout ce qu'elle a lancé."""
        raise self.missing

    # Processus

    def pids(self) -> set[int]:
        raise self.missing

    def processes(self, only: Iterable[int] | None = None) -> list[Running]:
        raise self.missing

    def process_signs(self, command: str, program: str) -> list[Finding]:
        return []

    def still_running(self, pid: int, started: str) -> bool:
        raise self.missing

    def stop(self, pid: int) -> None:
        """À n'appeler que depuis `Gate`, après un accord."""
        raise self.missing

    def own_use(self) -> tuple[int, float, float]:
        """Ce que Michel consomme : octets, secondes de processeur, durée."""
        raise self.missing

    # Raccourcis clavier

    def listen(self, actions: dict[str, Callable[[], object]]) -> None:
        """Pour un système où c'est l'application qui écoute ses raccourcis."""

    # Alertes

    @property
    def notifies(self) -> bool:
        """Sait montrer une alerte par-dessus les autres programmes."""
        return False

    def prepare_alerts(self, refused: Callable[[str], None]) -> None:
        """Demande au système le droit d'en montrer, quand l'utilisateur en veut.

        `refused` reçoit la raison d'un refus, parfois plus tard et d'un autre fil.
        """

    def clipboard_board(self) -> Any:
        """Pour un système qui ne prévient pas d'une copie : `mark` et `text`."""
        return None

    def clipboard_display(self) -> Any:
        """L'écran GTK qui voit les copies des autres applications, ou None."""
        return None

    def copied_image(self) -> bytes:
        """L'image copiée, en PNG, si le système la lit mieux que GTK."""
        return b""

    def alerts(self) -> Any:
        """De quoi montrer une alerte. La nouvelle remplace la précédente."""
        return NoAlerts()

    # Fenêtres

    def keep_top(self, width: int, height: int, grown: int) -> None:
        """Remet à sa place le haut d'une fenêtre qui a grandi de `grown`, si besoin."""

    # Capture d'écran

    def capture(self) -> Any:
        """Module qui ouvre l'outil de capture du système."""
        raise self.missing

    # Micro

    @property
    def hears(self) -> bool:
        """Sait ouvrir le micro."""
        return False

    def microphone(self) -> Any:
        """Classe qui ouvre le micro. À n'appeler qu'en réponse à un clic."""
        raise self.missing

    # Voix de Michel

    @property
    def speaks(self) -> bool:
        """Sait lire un texte avec une voix de la machine, et jouer un son."""
        return False

    def speaker(self) -> Any:
        """La voix de la machine, à utiliser avec `with`. Peut bloquer."""
        raise self.missing

    def player(self) -> Any:
        """De quoi jouer un son WAV gardé en mémoire."""
        raise self.missing

    # Clés des services

    def keyring(self) -> Any:
        return NoKeyring(self.missing)
