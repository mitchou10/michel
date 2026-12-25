"""D'où vient un programme : paquet du système, snap, administrateur, ou inconnu.

C'est une preuve « pour », là où les règles cherchent des signes « contre ». Chaque
système la cherche à sa façon : voir `platforms`.
"""

import os
import re
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

from michel.i18n import N, t
from michel.models import UNKNOWN_TRUST
from michel.platforms import system

# Origine -> (score maximal, description).
_KINDS = {
    "package": (100, N("paquet {name}, non modifié")),
    "changed": (UNKNOWN_TRUST, N("paquet {name}, mais fichier modifié depuis")),
    "snap": (100, N("snap {name}")),
    "builtin": (100, N("commande intégrée au terminal")),
    "sealed": (100, N("livré avec macOS, sur son volume protégé")),
    "apple": (100, N("signé par Apple")),
    "store": (75, N("signé par l'App Store")),
    "signed": (75, N("signé par {name}, développeur identifié par Apple")),
    "windows": (100, N("livré avec Windows, signé par Microsoft")),
    "publisher": (75, N("signé par {name}")),
    "homebrew": (
        UNKNOWN_TRUST,
        N("Homebrew {name}, dans un dossier que tout programme peut modifier"),
    ),
    "unchecked": (75, N("paquet {name}, contenu non vérifiable")),
    "system": (75, N("installé par un administrateur, hors paquet")),
    "service": (75, N("service du système {name}")),
    "declared": (75, N("{name}, d'après sa ligne de commande seulement")),
    "flatpak": (75, N("flatpak {name}, d'après ce qu'il annonce")),
    "inline": (75, N("code ou module donné dans la commande")),
    "unknown": (UNKNOWN_TRUST, N("inconnue : {name}")),
}


@dataclass(frozen=True)
class Origin:
    kind: str
    name: str = ""

    @property
    def cap(self) -> int:
        """Score que cette origine permet, sans aucun signe suspect."""
        return _KINDS[self.kind][0]

    @property
    def unknown(self) -> bool:
        return self.cap <= UNKNOWN_TRUST

    @property
    def verified(self) -> bool:
        """Contenu garanti par le paquet dont il vient, par Apple ou par Microsoft."""
        return self.kind in {"package", "snap", "sealed", "apple", "windows"}

    def __str__(self) -> str:
        name = self.name
        if name.startswith("/"):  # « /home/moi/./x » : plus lisible en « ~/x »
            name = os.path.normpath(name).replace(f"{Path.home()}/", "~/", 1)
        return t(_KINDS[self.kind][1], name=name)


def worst(origins: list[Origin]) -> Origin:
    """Une chaîne ne vaut que son maillon le moins sûr."""
    # À égalité, un vrai programme en dit plus que « cd ».
    return min(origins, key=lambda origin: (origin.cap, origin.kind == "builtin"))


def find(paths: list[str]) -> dict[str, Origin]:
    """Origine de chaque fichier."""
    return system().origins(paths)


# Lecture d'une ligne de commande

_INTERPRETER = re.compile(
    r"(?:[Pp]ython[\d.]*|osascript|(?:ba|da|z|k|fi)?sh|perl[\d.]*|ruby[\d.]*|node|php[\d.]*|gjs"
    r"|java|lua[\d.]*)(?:\.exe)?$|(?i:powershell|pwsh|cmd|[cw]script|mshta)(?:\.exe)?$"
)
_BUILTINS = set(
    "alias bg break cd command continue declare dirs disown echo enable eval exec exit "
    "export false fg getopts hash help history jobs let local popd printf pushd pwd "
    "read readonly return set shift shopt test times trap true type typeset ulimit "
    "umask unalias unset wait [ [[ :".split()
)
_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "("}
_CLOSING = {"for", "case", "select", "function", "fi", "done", "esac", "}"}
_WRAPPERS = {"sudo", "env", "nohup", "nice", "time", "exec", "command", "xargs"}


def interprets(program: str) -> bool:
    """Ce programme exécute-t-il le code d'un autre fichier ?"""
    return bool(_INTERPRETER.match(os.path.basename(program).lstrip("-")))


def script(argv: list[str]) -> str | None:
    """Script lu par un interpréteur : son chemin, "" si le code est dans la commande.

    None si ce n'est pas un interpréteur, ou s'il n'a reçu aucun script.
    """
    if not argv or not interprets(argv[0]):
        return None
    shell = argv[0].endswith("sh")
    for argument in argv[1:]:
        if re.fullmatch(r"-[a-zA-Z]*c" if shell else r"-\w*[cmep]|--eval", argument):
            return ""
        if not argument.startswith("-"):
            return argument
    return None


def _segments(command: str) -> list[tuple[list[str], bool]]:
    """Découpe en commandes simples : (mots, reçoit la sortie de la précédente)."""
    lines = [x for x in command.splitlines() if not x.lstrip().startswith("#")]
    lexer = shlex.shlex(" ; ".join(lines), posix=True, punctuation_chars="();<>|&")
    lexer.whitespace_split, lexer.commenters = True, ""
    segments, words, piped, skip, closed = [], [], False, False, False
    for token in lexer:
        if set(token) <= set("<>&") and set(token) & set("<>"):
            skip = True  # le mot suivant est un fichier
        elif set(token) <= set("();<>|&"):
            segments.append((words, piped))
            words, piped = [], token in {"|", "|&"}
            closed = token.endswith(")")
        elif skip:
            skip = False
        elif not closed:  # après « $(…) », ce sont encore des arguments
            words.append(token)
    return [*segments, (words, piped)]


def _programs(command: str, depth: int = 0) -> list[Origin | str]:
    """Programmes et scripts que lancerait la commande : chemins, ou origine trouvée."""
    found: list[Origin | str] = []
    for words, piped in _segments(command):
        for word in words:
            for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", word):
                if depth < 3:
                    found += _programs("".join(inner), depth + 1)
        while words:
            name = words[0]
            if re.match(r"\w+=", name) or name in _KEYWORDS:
                words = words[1:]
                continue
            if name in _CLOSING:
                break
            if name in _WRAPPERS:
                if path := shutil.which(name):
                    found.append(path)
                words = words[1:]
                while words and words[0].startswith("-"):
                    valued = words[0] in {"-u", "-g", "-n", "-I", "-P"}
                    words = words[2 if valued else 1 :]
                continue
            if name in _BUILTINS:
                found.append(Origin("builtin"))
                break
            path = os.path.expanduser(name) if "/" in name else shutil.which(name)
            found.append(path or Origin("unknown", name))
            code = script(words)
            if code == "":
                found.append(Origin("inline"))
            elif code:
                found.append(os.path.expanduser(code))
            elif piped and interprets(name):
                found.append(Origin("unknown", t("code reçu d'une autre commande")))
            break
    return found


def of_command(command: str) -> Origin:
    """Origine la moins sûre parmi les programmes que lancerait la commande."""
    if not system().posix_shell:
        return system().command_origin(command)
    try:
        programs = _programs(command)
    except ValueError:  # guillemets non fermés
        programs = []
    if not programs:
        return Origin("unknown", t("commande non reconnue"))
    # Un chemin relatif part du dossier où Michel exécute les commandes.
    paths = {p: os.path.join(Path.home(), p) for p in programs if isinstance(p, str)}
    origins = find(list(paths.values()))
    return worst([origins[paths[p]] if isinstance(p, str) else p for p in programs])
