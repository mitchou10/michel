"""Qui a fait un programme, d'après macOS et sa signature.

Rien n'est exécuté, sauf `codesign`, qui relit le fichier sur place. Une signature dit
qui a fait un programme, pas qu'il est sans danger. Michel ne vérifie pas si Apple l'a
examiné (« notarisé ») ni si la signature a été révoquée : il faudrait Internet.
"""

import os
import re
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from michel.origin import Origin
from michel.platforms.posix import protected

_CODESIGN = "/usr/bin/codesign"
_BREW = re.compile(r"/(?:opt/homebrew|usr/local)/Cellar/([^/]+)/")
_SYSTEM = re.compile(r"/(?:System/(?!Volumes/)|usr/(?!local/)|bin/|sbin/)")
_APPLE = "Software Signing"
_STORE = "Apple Mac OS Application Signing"
_DEVELOPER = "Developer ID Application: "
# Apple, l'App Store, ou un développeur identifié. Une signature faite chez soi, ou avec
# un compte de développement gratuit, ne passe pas.
_REQUIREMENT = (
    "anchor apple or anchor apple generic and ("
    "certificate leaf[field.1.2.840.113635.100.6.1.9] exists or "
    "certificate 1[field.1.2.840.113635.100.6.2.6] exists and "
    "certificate leaf[field.1.2.840.113635.100.6.1.13] exists)"
)

_cache: dict[str, tuple[tuple, Origin]] = {}


def _codesign(*args: str) -> tuple[int, str]:
    try:
        done = subprocess.run(
            [_CODESIGN, *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return done.returncode, done.stdout


def signer(details: str) -> Origin | None:
    """Lit `codesign -dvv`. À n'appeler qu'une fois la signature vérifiée."""
    match = re.search(r"^Authority=(.+)$", details, re.MULTILINE)
    if not match:
        return None
    leaf = match[1].strip()  # le premier certificat est celui du programme
    if leaf == _APPLE:
        return Origin("apple")
    if leaf == _STORE:
        return Origin("store")
    if leaf.startswith(_DEVELOPER):
        return Origin("signed", leaf.removeprefix(_DEVELOPER))
    return None


def _signed(path: str) -> Origin | None:
    code, _ = _codesign("--verify", "--strict", f"-R={_REQUIREMENT}", path)
    if code != 0:
        return None
    code, details = _codesign("-dvv", path)
    return signer(details) if code == 0 else None


def _sealed(path: str, info: os.stat_result) -> bool:
    """Sur le volume de macOS : en lecture seule, et vérifié au démarrage.

    `st_dev` ne suffit pas : macOS donne le même numéro au volume de tes fichiers. C'est
    donc le volume de ce fichier qui doit être en lecture seule, pas celui de « / ».
    """
    return (
        bool(_SYSTEM.match(path))
        and info.st_uid == 0
        and info.st_dev == os.stat("/").st_dev
        and bool(os.statvfs(path).f_flag & os.ST_RDONLY)
    )


def _judge(path: str, info: os.stat_result) -> Origin:
    if _sealed(path, info):
        return Origin("sealed")
    if brew := _BREW.match(path):
        # Ce dossier t'appartient : tout programme lancé par toi peut le modifier. Et
        # Homebrew signe sans identité : inutile de relire le fichier pour l'apprendre.
        return Origin("homebrew", brew[1])
    if found := _signed(path):
        return found
    return Origin("system") if protected(Path(path)) else Origin("unknown", path)


def _find(path: str) -> Origin:
    try:
        real = os.path.realpath(path)
        info = os.stat(real)
        if not stat.S_ISREG(info.st_mode):
            return Origin("unknown", path)
        mark = (real, info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns)
        known = _cache.get(path)
        if known and known[0] == mark:
            return known[1]
        found = _judge(real, info)
        after = os.stat(real)
    except (OSError, ValueError):
        return Origin("unknown", path)
    if (after.st_ino, after.st_ctime_ns) != (info.st_ino, info.st_ctime_ns):
        return Origin("unknown", path)  # remplacé pendant la vérification
    _cache[path] = (mark, found)
    return found


def find(paths: list[str]) -> dict[str, Origin]:
    """Origine de chaque fichier. Les réponses sont gardées tant qu'il ne change pas."""
    unique = list(dict.fromkeys(paths))
    # `codesign` relit tout le programme : plusieurs à la fois, sinon c'est trop long.
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(zip(unique, pool.map(_find, unique), strict=True))
