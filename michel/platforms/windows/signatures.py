"""Qui a fait un programme, d'après sa signature Windows (Authenticode).

Rien n'est exécuté : PowerShell relit le fichier sur place. Beaucoup de fichiers de
Windows sont signés à part, dans un catalogue, et PowerShell sait aussi les reconnaître.
Une signature dit qui a fait un programme, pas qu'il est sans danger. Michel ne vérifie
pas si elle a été révoquée : il faudrait Internet.
"""

import json
import os
import subprocess

from michel.origin import Origin
from michel.platforms.windows import commands

_TIMEOUT = 60
_MAX_VARIABLE = 30_000  # Windows en accepte 32 767
# Les modules sont pris à leur place : ceux du dossier de l'utilisateur passeraient
# avant, et n'importe quel programme peut y écrire. Les chemins arrivent par une
# variable, jamais dans la commande : le nom d'un fichier ne peut pas en devenir une.
_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
foreach ($name in 'Security', 'Utility') {
    $module = "Microsoft.PowerShell.$name"
    Import-Module "$PSHOME\Modules\$module\$module.psd1"
}
$paths = $env:MICHEL_PATHS | Microsoft.PowerShell.Utility\ConvertFrom-Json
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


def _groups(paths: list[str]) -> list[list[str]]:
    """PowerShell est long à ouvrir : le plus de fichiers possible à chaque fois."""
    groups: list[list[str]] = []
    room = 0
    for path in paths:
        size = len(json.dumps(path)) + 2
        if size > room:
            groups.append([])
            room = _MAX_VARIABLE
        groups[-1].append(path)
        room -= size
    return groups


def _ask(paths: list[str]) -> str:
    try:
        done = subprocess.run(
            [commands.powershell(), *commands.arguments(_SCRIPT)],
            env={**os.environ, "MICHEL_PATHS": json.dumps(paths)},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=_TIMEOUT,
            creationflags=commands.NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.decode(errors="replace")


def read(answer: str) -> dict[str, Origin]:
    """Seuls les fichiers dont la signature est valide : les autres restent inconnus."""
    found = {}
    for line in answer.splitlines():
        try:
            data = json.loads(line)
        except ValueError:
            continue
        if not isinstance(data, dict) or data.get("valid") is not True:
            continue
        path, name = data.get("path"), data.get("name")
        if not isinstance(path, str) or not isinstance(name, str) or not name:
            continue
        windows = data.get("windows") is True
        found[path] = Origin("windows") if windows else Origin("publisher", name)
    return found


def find(paths: list[str]) -> dict[str, Origin]:
    """Origine de chaque fichier. Sans réponse, elle reste inconnue."""
    files = [path for path in dict.fromkeys(paths) if os.path.isfile(path)]
    signed: dict[str, Origin] = {}
    for group in _groups(files):
        signed |= read(_ask(group))
    return {path: signed.get(path) or Origin("unknown", path) for path in paths}
