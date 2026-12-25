"""Comprend, par des règles simples et locales, ce qu'on tape dans la barre."""

import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from michel.i18n import meta
from michel.platforms import system
from michel.rules import LOW, check_text

_POLITE = re.compile(
    r"^(?:(?:est[- ]ce que|dis[- ]moi si|v[ée]rifie[rz]?|analyse[rz]?|regarde|"
    r"check|scan(?:ne)?)\s+)+(?:si\s+|la commande\s+|le fichier\s+)*",
    re.I,
)
_QUESTION = re.compile(
    r"\s+(?:est|c'est|serait)\s+(?:s[ûu]re?|l[ée]gitime|dangereu(?:x|se)|fiable)"
    r"\s*\??$",
    re.I,
)
_CLIPBOARD = re.compile(
    r"^(?:(?:le|mon|ce que j'ai)\s+)?(?:presse[- ]papiers?|clipboard|copi[ée])\s*\??$",
    re.I,
)
_WINDOW = re.compile(
    r"^(?:ouvre(?:[- ]toi)?|(?:ouvre |montre )?la fen[êe]tre|fen[êe]tre)$",
    re.I,
)
_CAPTURE = re.compile(
    r"^(?:(?:fai[st]|prends?|analyse[rz]?)\s+)?(?:une\s+)?"
    r"(?:capture(?:\s+d'[ée]cran)?|screenshot)$",
    re.I,
)
_CHATS = re.compile(
    r"^(?:(?:montre|ouvre)\s+)?(?:l'|mes\s+|les\s+)?"
    r"(?:historique|conversations?|sessions?|chats?)$",
    re.I,
)
_SETTINGS = re.compile(
    r"^(?:ouvre\s+)?(?:les\s+)?(?:r[ée]glages?|param[èe]tres?|options?|config(?:uration)?)$",
    re.I,
)
_USAGE = re.compile(
    r"^(?:(?:montre|ouvre)\s+)?(?:mes\s+|ma\s+|les\s+|la\s+)?"
    r"(?:stats?|statistiques?|conso(?:mmation)?|tokens?)\s*\??$",
    re.I,
)
_PROCESSES = re.compile(
    r"^(?:(?:montre|ouvre|analyse|v[ée]rifie|liste)\s+)?(?:les\s+|mes\s+)?"
    r"(?:process(?:us)?|ce qui tourne)(?:\s+(?:qui tournent|en cours))?\s*\??$",
    re.I,
)
_HELLO = re.compile(r"^(?:bonjour|bonsoir|salut|coucou|hello)(?:\s+michel)?\W*$", re.I)
_HELP = re.compile(r"^(?:aide|help|\?|que sais[- ]tu faire\s*\??)$", re.I)
# Ni `cmd` ni PowerShell ne gardent ces commandes dans des fichiers.
_WINDOWS = re.compile(
    r"(?:(?:add|clear|copy|get|install|invoke|move|new|out|remove|rename|set|start|stop"
    r"|test|uninstall|write)-[a-z]{3,}|(?:dir|type|copy|move|del|ren|md|rd|cls|set|start"
    r"|ver|vol|assoc))(?:\s|$)",
    re.I,
)
_BUILTINS = {"cd", "eval", "exec", "export", "history", "source", "unset", "alias"}


def _as_file(text: str) -> Path | None:
    value = text.strip("\"'")
    if value.startswith("file://"):
        value = url2pathname(urlsplit(value).path)
    path = Path(value)
    if not (value.startswith(("/", "~/", "./")) or path.is_absolute()):
        return None
    # Sous Windows, un chemin réseau enverrait l'identité de l'utilisateur au serveur.
    if path.drive.startswith("\\\\"):
        return None
    try:
        path = path.expanduser()
        return path if path.is_file() else None
    except (OSError, RuntimeError, ValueError):
        return None


def _is_command(text: str) -> bool:
    words = re.sub(r"^(?:\w+=\S*\s+)+", "", text).split()
    if not words:
        return False
    if words[0] in _BUILTINS or shutil.which(words[0]):
        return True
    if not system().posix_shell and _WINDOWS.match(text):
        return True
    return any(penalty > LOW for penalty, _ in check_text(text))


def _any_of(words: list[str]) -> str:
    return "|".join(re.escape(word) for word in words)


def _translated(text: str) -> tuple[str, str]:
    """Mots de la langue choisie : (intention, texte sans la tournure de politesse).

    Le français reste toujours compris, en plus.
    """
    if words := meta("_before"):
        polite = _any_of(words)
        text = re.sub(rf"^(?:(?:{polite})\s+)+", "", text, flags=re.I)
    # Sans « ? », le dernier mot peut faire partie de la commande.
    if text.endswith("?") and (words := meta("_after")):
        question = _any_of(words)
        text = re.sub(rf"\s+(?:{question})\s*\?$", "", text, flags=re.I)
    plain = text.casefold().strip(" ?!.")
    found = (name for name, words in meta("_words").items() if plain in words)
    return next(found, ""), text


def understand(text: str) -> tuple[str, str | Path]:
    """Renvoie (intention, contenu).

    Une phrase incomprise donne « unknown » : la noter comme une commande lui
    donnerait à tort un bon score.
    """
    text = text.strip()
    for name, pattern in (
        ("hello", _HELLO),
        ("help", _HELP),
        ("window", _WINDOW),
        ("capture", _CAPTURE),
        ("chats", _CHATS),
        ("settings", _SETTINGS),
        ("processes", _PROCESSES),
        ("usage", _USAGE),
    ):
        if pattern.match(text):
            return name, ""
    intent, text = _translated(text)
    if intent:
        return intent, ""
    asked = _QUESTION.sub("", _POLITE.sub("", text)).strip()
    if _CLIPBOARD.match(asked):
        return "clipboard", ""
    if path := _as_file(asked):
        return "file", path
    if asked and _is_command(asked):
        return "command", asked
    return "unknown", ""
