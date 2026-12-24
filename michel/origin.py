"""D'où vient un programme : paquet du système, snap, administrateur, ou inconnu.

C'est une preuve « pour », là où les règles cherchent des signes « contre ». Rien n'est
exécuté, sauf `dpkg-query`, qui lit la base des paquets installés.
"""

import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

from michel.i18n import N, t
from michel.models import UNKNOWN_TRUST

_INFO = Path("/var/lib/dpkg/info")
_DPKG = "/usr/bin/dpkg-query"

# Origine -> (score maximal, description).
_KINDS = {
    "package": (100, N("paquet {name}, non modifié")),
    "changed": (UNKNOWN_TRUST, N("paquet {name}, mais fichier modifié depuis")),
    "snap": (100, N("snap {name}")),
    "builtin": (100, N("commande intégrée au terminal")),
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
        """Contenu garanti par le paquet dont il vient."""
        return self.kind in {"package", "snap"}

    def __str__(self) -> str:
        name = self.name
        if name.startswith("/"):  # « /home/moi/./x » : plus lisible en « ~/x »
            name = os.path.normpath(name).replace(f"{Path.home()}/", "~/", 1)
        return t(_KINDS[self.kind][1], name=name)


def worst(origins: list[Origin]) -> Origin:
    """Une chaîne ne vaut que son maillon le moins sûr."""
    # À égalité, un vrai programme en dit plus que « cd ».
    return min(origins, key=lambda origin: (origin.cap, origin.kind == "builtin"))


_cache: dict[str, tuple[tuple, Origin]] = {}


def _protected(path: Path) -> bool:
    """Seul l'administrateur peut modifier ce fichier et les dossiers qui y mènent."""
    for part in (path, *path.parents):
        info = part.lstat()
        shared = info.st_mode & stat.S_IWOTH or (
            info.st_mode & stat.S_IWGRP and info.st_gid != 0
        )
        if info.st_uid != 0 or shared:
            return False
    return True


def _packages(paths: list[str]) -> dict[str, str]:
    """Paquet de chaque fichier, en une seule recherche."""
    # dpkg-query comprend * ? [ \ comme des motifs.
    safe = [path for path in paths if not re.search(r"[*?\[\\\n]", path)]
    if not safe:
        return {}
    try:
        output = subprocess.run(
            [_DPKG, "-S", *safe],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    found = {}
    for line in output.splitlines():
        names, _, path = line.partition(": ")
        if path in safe and not names.startswith("diversion"):
            found[path] = names.split(", ")[0]
    return found


def _intact(path: str, package: str) -> bool | None:
    """Le fichier est-il celui du paquet ? None si le paquet ne permet pas de savoir."""
    for name in (package, package.partition(":")[0]):
        try:
            sums = (_INFO / f"{name}.md5sums").read_text(errors="replace")
        except OSError:
            continue
        for line in sums.splitlines():
            expected, _, listed = line.partition("  ")
            if f"/{listed}" == path:
                with open(path, "rb") as handle:
                    return hashlib.file_digest(handle, "md5").hexdigest() == expected
    return None


def _snap(path: Path) -> Origin | None:
    parts = path.parts
    if len(parts) < 4 or parts[1] != "snap" or not os.statvfs(path).f_flag & 1:
        return None  # un vrai snap est monté en lecture seule
    # Révision « x1 » : installé à la main, sans la signature du magasin.
    kind = "unchecked" if parts[3].startswith("x") else "snap"
    return Origin(kind, parts[2])


def find(paths: list[str]) -> dict[str, Origin]:
    """Origine de chaque fichier. Les réponses sont gardées tant qu'il ne change pas."""
    found, search = {}, {}
    for path in dict.fromkeys(paths):
        found[path] = Origin("unknown", path)
        try:
            real = os.path.realpath(path)
            info = os.stat(real)
            if not stat.S_ISREG(info.st_mode):
                continue
            mark = (
                real,
                info.st_dev,
                info.st_ino,
                info.st_size,
                info.st_ctime_ns,
            )
            known = _cache.get(path)
            if known and known[0] == mark:
                found[path] = known[1]
            elif path.startswith("/snap/bin/") and _protected(Path("/snap/bin")):
                found[path] = Origin("snap", Path(path).name.partition(".")[0])
            elif _protected(Path(real)):
                found[path] = _snap(Path(real)) or Origin("system")
                if found[path].kind == "system":
                    search[path] = mark
        except (OSError, ValueError):
            continue
    packages = _packages(sorted({mark[0] for mark in search.values()}))
    for path, mark in search.items():
        if package := packages.get(mark[0]):
            try:
                intact = _intact(mark[0], package)
            except OSError:
                intact = None
            kind = {True: "package", False: "changed", None: "unchecked"}[intact]
            found[path] = Origin(kind, package.partition(":")[0])
        _cache[path] = (mark, found[path])
    return found


# Lecture d'une ligne de commande

_INTERPRETER = re.compile(
    r"(?:python[\d.]*|(?:ba|da|z|k|fi)?sh|perl[\d.]*|ruby[\d.]*|node|php[\d.]*|gjs"
    r"|java|lua[\d.]*)$"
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
