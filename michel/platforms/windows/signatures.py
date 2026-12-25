"""Qui a fait un programme, d'après sa signature Windows (Authenticode).

Rien n'est exécuté : PowerShell relit le fichier sur place. Beaucoup de fichiers de
Windows sont signés à part, dans un catalogue, et PowerShell sait aussi les reconnaître.
Une signature dit qui a fait un programme, pas qu'il est sans danger. Michel ne vérifie
pas si elle a été révoquée : il faudrait Internet.
"""

import json
import ntpath
import os

from michel.origin import Origin
from michel.platforms.windows import shell

_SCRIPT = r"""
$paths = $env:MICHEL_ASK | Microsoft.PowerShell.Utility\ConvertFrom-Json
foreach ($path in $paths) {
    $found = @{ path = $path; valid = $false; windows = $false; name = '' }
    try {
        $s = Microsoft.PowerShell.Security\Get-AuthenticodeSignature -LiteralPath $path
        $found.valid = "$($s.Status)" -eq 'Valid'
        $found.windows = [bool]$s.IsOSBinary
        if ($s.SignerCertificate) {
            $found.name = $s.SignerCertificate.GetNameInfo('SimpleName', $false)
        }
    } catch { }
    Microsoft.PowerShell.Utility\ConvertTo-Json -Compress $found
}
"""
# Seul l'administrateur peut y écrire : la réponse reste vraie tant que rien ne change.
# Pas tout le dossier de Windows : certains de ses sous-dossiers sont ouverts à tous.
_FIXED = {
    "",
    "system32",
    "syswow64",
    "system32\\wbem",
    "system32\\windowspowershell\\v1.0",
}
_cache: dict[str, tuple[tuple, Origin]] = {}


def _mark(path: str) -> tuple | None:
    """Ce qui change avec le fichier. None ailleurs que dans les dossiers protégés."""
    root = os.environ.get("SYSTEMROOT", "").casefold()
    folder, inside = ntpath.dirname(path).casefold(), ""
    if not root or folder != root:
        if not root or not folder.startswith(f"{root}\\"):
            return None
        inside = folder[len(root) + 1 :]
    if inside not in _FIXED:
        return None
    info = os.stat(path)
    return info.st_ino, info.st_size, info.st_mtime_ns


def _groups(paths: list[str]) -> list[list[str]]:
    """PowerShell est long à ouvrir : le plus de fichiers possible à chaque fois."""
    groups: list[list[str]] = []
    room = 0
    for path in paths:
        size = len(json.dumps(path)) + 2
        if size > room:
            groups.append([])
            room = shell.MAX_ASK - 2
        groups[-1].append(path)
        room -= size
    return groups


def read(answer: str) -> dict[str, Origin]:
    """Seuls les fichiers dont la signature est valide : les autres restent inconnus."""
    found = {}
    for data in shell.lines(answer):
        path, name = data.get("path"), data.get("name")
        if data.get("valid") is not True or not isinstance(path, str):
            continue
        if not isinstance(name, str) or not name:
            continue
        windows = data.get("windows") is True
        found[path] = Origin("windows") if windows else Origin("publisher", name)
    return found


def find(paths: list[str]) -> dict[str, Origin]:
    """Origine de chaque fichier. Sans réponse, elle reste inconnue."""
    found, marks = {}, {}
    for path in dict.fromkeys(paths):
        found[path] = Origin("unknown", path)
        try:
            if not os.path.isfile(path):
                continue
            marks[path] = mark = _mark(path)
        except (OSError, ValueError):
            continue
        known = _cache.get(path)
        if mark and known and known[0] == mark:
            found[path] = known[1]
            del marks[path]
    for group in _groups(list(marks)):
        for path, source in read(shell.ask(_SCRIPT, json.dumps(group))).items():
            if path in marks:
                found[path] = source
                if mark := marks[path]:
                    _cache[path] = (mark, source)
    return found
