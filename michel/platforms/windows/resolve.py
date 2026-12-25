"""Quels programmes une commande PowerShell lancerait-elle ? Rien n'est exécuté.

C'est PowerShell lui-même qui découpe la commande : le faire ici donnerait un autre
résultat que le sien dans certains cas. Dès qu'un nom n'est connu qu'au moment de
l'exécution, ou qu'une commande en lance une autre, l'origine reste inconnue.
"""

import json

from michel import origin
from michel.i18n import t
from michel.origin import Origin
from michel.platforms.windows import shell

_SCRIPT = r"""
$PSModuleAutoLoadingPreference = 'None'  # chercher un nom ne doit charger aucun module
$errors = $null
foreach ($line in ($env:MICHEL_ASK | Microsoft.PowerShell.Utility\ConvertFrom-Json)) {
    $tree = [Management.Automation.Language.Parser]::ParseInput(
        $line, [ref]$null, [ref]$errors)
}
function Say($kind, $name) {
    $said = @{ kind = $kind; name = "$name" }
    Microsoft.PowerShell.Utility\ConvertTo-Json -Compress $said
}
if ($errors.Count) { Say 'broken' ''; return }
foreach ($node in $tree.FindAll({ $true }, $true)) {
    $type = $node.GetType().Name
    if ($type -in 'InvokeMemberExpressionAst', 'TypeDefinitionAst',
        'UsingStatementAst', 'FunctionDefinitionAst') { Say 'code' ''; continue }
    if ($type -ne 'CommandAst') { continue }
    $name = $node.GetCommandName()
    if (-not $name) { Say 'hidden' $node.CommandElements[0].Extent.Text; continue }
    $found = $null
    if ($name -notmatch '[*?\[\]]') {
        $found = Microsoft.PowerShell.Core\Get-Command -Name $name -ErrorAction Ignore |
            Microsoft.PowerShell.Utility\Select-Object -First 1
    }
    if ("$($found.CommandType)" -eq 'Alias') { $found = $found.ResolvedCommand }
    switch ("$($found.CommandType)") {
        'Application' { Say 'program' $found.Path }
        'Cmdlet' { Say 'cmdlet' "$($found.ModuleName)\$($found.Name)" }
        'Function' { Say 'cmdlet' "$($found.ModuleName)\$($found.Name)" }
        default { Say 'hidden' $name }
    }
}
Say 'end' ''
"""
_MODULES = {
    "microsoft.powershell.core",
    "microsoft.powershell.management",
    "microsoft.powershell.security",
    "microsoft.powershell.utility",
}
# Elles lancent autre chose que Michel ne voit pas, ou chargent du code.
_LAUNCHERS = {
    "add-type",
    "enter-pssession",
    "import-module",
    "invoke-command",
    "invoke-expression",
    "invoke-item",
    "new-module",
    "new-object",
    "new-pssession",
    "new-service",
    "register-engineevent",
    "register-objectevent",
    "restart-service",
    "set-alias",
    "new-alias",
    "import-alias",
    "start-job",
    "start-process",
    "start-service",
    "update-typedata",
}
_HOSTS = {
    "bash.exe",
    "certutil.exe",
    "cmstp.exe",
    "dotnet.exe",
    "hh.exe",
    "pcalua.exe",
    "sudo.exe",
    "wt.exe",
    "conhost.exe",
    "explorer.exe",
    "forfiles.exe",
    "installutil.exe",
    "msbuild.exe",
    "msiexec.exe",
    "regsvr32.exe",
    "regasm.exe",
    "regsvcs.exe",
    "rundll32.exe",
    "runas.exe",
    "schtasks.exe",
    "wmic.exe",
    "wsl.exe",
}


def _hidden(name: str) -> Origin:
    return Origin("unknown", name[:80])


def read(answer: str) -> list[Origin | str]:
    """Origines déjà trouvées, et chemins des programmes à vérifier."""
    found: list[Origin | str] = []
    ended = False
    for data in shell.lines(answer):
        kind, name = data.get("kind"), data.get("name")
        if not isinstance(name, str):
            return []
        ended = kind == "end"
        if kind == "code":
            found.append(Origin("inline"))
        elif kind == "cmdlet":
            module, _, command = name.casefold().rpartition("\\")
            own = module in _MODULES and command not in _LAUNCHERS
            found.append(Origin("builtin") if own else _hidden(name.split("\\")[-1]))
        elif kind == "program":
            program = name.replace("/", "\\").rpartition("\\")[2]
            hosted = program.casefold() in _HOSTS or origin.interprets(program)
            # `cmd /c …` ou `python x.py` : c'est la suite qui compte.
            found.append(_hidden(program) if hosted else name)
        elif kind != "end":
            found.append(_hidden(name) if name else _hidden(t("commande non reconnue")))
    # Une réponse coupée en route ne prouve rien.
    return found if ended else []


def of_command(command: str) -> Origin:
    programs = read(shell.ask(_SCRIPT, json.dumps([command])))
    if not programs:
        return Origin("unknown", t("commande non reconnue"))
    paths = [p for p in programs if isinstance(p, str)]
    origins = origin.find(paths) if paths else {}
    return origin.worst([origins[p] if isinstance(p, str) else p for p in programs])
