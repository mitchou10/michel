"""Paquet Ubuntu ou snap dont vient un fichier.

Rien n'est exécuté, sauf `dpkg-query`, qui lit la base des paquets installés.
"""

import hashlib
import os
import re
import stat
import subprocess
from pathlib import Path

from michel.origin import Origin

_INFO = Path("/var/lib/dpkg/info")
_DPKG = "/usr/bin/dpkg-query"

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
            encoding="utf-8",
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
            sums = (_INFO / f"{name}.md5sums").read_text(
                errors="replace", encoding="utf-8"
            )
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
