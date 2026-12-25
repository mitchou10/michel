"""Commandes PowerShell et `cmd` suspectes. Rien n'est exécuté.

Ces règles servent sur tous les systèmes : un script Windows peut arriver par un
téléchargement ou une copie, même sous Linux.
"""

import base64
import re

from michel.i18n import N
from michel.models import CRITICAL, HIGH, LOW, MEDIUM

_NET = (
    r"(?:\b(?:iwr|irm|curl|wget|invoke-webrequest|invoke-restmethod|start-bitstransfer)"
    r"\b|\.?download(?:string|data|file)\b|\bnet\.webclient\b)"
)
_RUN = r"(?:\biex\b|\binvoke-expression\b|\[scriptblock\]::create\b)"
_SHELL = r"\b(?:powershell|pwsh)(?:\.exe)?\b"
_START = r"(?:^|[;&|({]\s*|/[ck]\s+)"
_ROOT = (
    r"[\"']?(?:[a-z]:[\\/]?|%(?:systemdrive|systemroot|userprofile)%[\\/]?"
    r"|\$(?:home|env:(?:systemdrive|systemroot|userprofile))[\\/]?|~[\\/]?)"
    r"\*?[\"']?"
)
_END = r"(?=\s|[;&|]|$)"
_AUTORUN = r"currentversion[\\/]+run(?:once)?\b"

# « … » sépare des morceaux à trouver dans l'ordre sur une même ligne, « ¶ » dans tout
# le texte. Un seul grand motif avec `.*` prendrait des minutes sur un texte piégé.
_RULES: list[tuple[int, str, list[str]]] = [
    (
        HIGH,
        N("exécute directement un script venu d'internet, sans pouvoir le relire"),
        [rf"{_NET}…\|\s*{_RUN}", rf"{_RUN}…{_NET}"],
    ),
    (
        HIGH,
        N("commande Windows masquée, typique des faux CAPTCHA"),
        [
            rf"{_SHELL}…\s[-/–—]e(?:c|n[a-z]*)?\s+[\"']?[a-z0-9+/=]{{20}}",
            r"\bmshta(?:\.exe)?\s+[\"']?(?:https?:|javascript:|vbscript:)",
        ],
    ),
    (
        HIGH,
        N("imite une vérification CAPTCHA"),
        [
            r"\b(?:powershell|pwsh|mshta|msiexec|cmd|curl)\b…#"
            r"…captcha|not a robot|pas un robot|cloudflare|verif(?:y|ication)",
        ],
    ),
    (
        CRITICAL,
        N("ouvre un accès à distance vers ta machine"),
        [rf"\bnet\.sockets\.tcpclient\b¶{_RUN}|\bcmd(?:\.exe)?\b|{_SHELL}"],
    ),
    (
        HIGH,
        N("détourne un outil de Windows pour télécharger ou lancer un programme"),
        [
            r"\bcertutil(?:\.exe)?\b…[-/](?:urlcache|verifyctl|decode(?:hex)?)\b",
            r"\bbitsadmin(?:\.exe)?\b…/(?:transfer|addfile)\b",
            r"\bregsvr32(?:\.exe)?\b…/i:[\"']?https?:|\bscrobj\.dll",
            r"\brundll32(?:\.exe)?\b…javascript:|https?:|\\\\\w",
            r"\bmsiexec(?:\.exe)?\b…\s[\"']?https?:",
            r"\bwmic(?:\.exe)?\b…\bprocess\b…\bcall\s+create\b",
        ],
    ),
    (
        HIGH,
        N("désactive une protection du système"),
        [
            r"\b(?:add|set)-mppreference\b…-(?:exclusion|disable)\w",
            r"\bnetsh\b…firewall\b…\b(?:state|opmode)\s+(?:off|disable)",
            r"\bset-netfirewallprofile\b…-enabled\s+(?:\$?false|0)\b",
            r"\b(?:sc(?:\.exe)?\s+(?:stop|delete|config)|net\s+stop|stop-service)\b"
            r"[^\n;|&]{0,200}\b(?:windefend|wdnissvc|mpssvc|wscsvc|sense)\b",
            r"\bdisable(?:antispyware|realtimemonitoring)\b",
            r"\benablelua\b…\s0\b",
            r"\bbcdedit\b…testsigning\s+on|recoveryenabled\s+(?:no|off)",
            r"\bamsi(?:utils|initfailed|scanbuffer)\b",
        ],
    ),
    (
        CRITICAL,
        N("supprime les sauvegardes de Windows, comme un rançongiciel"),
        [
            r"\bvssadmin(?:\.exe)?\s+(?:delete|resize)\s+shadow",
            r"\bwmic(?:\.exe)?\s+shadowcopy\s+delete",
            r"\bwin32_shadowcopy\b…\.delete\(|\bremove-",
            r"\bwbadmin(?:\.exe)?\s+delete\b",
        ],
    ),
    (
        CRITICAL,
        N("supprime tout le système ou ton dossier personnel"),
        [
            r"\b(?:remove-item|ri|rm|del|erase|rd|rmdir)\b"
            r"(?=[^\n;|&]{0,300}?\s(?:-r\w*|/s)\b)"
            rf"[^\n;|&]{{0,300}}?\s{_ROOT}{_END}",
        ],
    ),
    (
        CRITICAL,
        N("écrit directement sur un disque : les données peuvent être perdues"),
        [
            rf"{_START}format(?:\.com)?\s+[a-z]:",
            r"\b(?:format-volume|clear-disk)\s+-",
            r"\\\\\.\\physicaldrive\d",
        ],
    ),
    (
        HIGH,
        N("lit les mots de passe enregistrés par Windows"),
        [
            r"\bmimikatz\b|\bsekurlsa\b|\bntds\.dit\b",
            r"\bcomsvcs(?:\.dll)?\b…\bminidump\b",
            r"\bprocdump\w*(?:\.exe)?\b…\blsass\b",
            r"\breg(?:\.exe)?\s+save\s+[\"']?(?:hklm|hkey_local_machine)"
            r"\\(?:sam|system|security)\b",
            r"\bvaultcmd\b…/list",
            r"\bnetsh\s+wlan\b…\bkey=clear\b",
        ],
    ),
    (
        MEDIUM,
        N("s'installe pour se relancer automatiquement"),
        [
            rf"\breg(?:\.exe)?\s+add\b…{_AUTORUN}",
            rf"\b(?:new|set)-itemproperty\b…{_AUTORUN}",
            r"\bschtasks(?:\.exe)?\b…/create\b",
            r"\bregister-scheduledtask\b|\bnew-service\b|\bsc(?:\.exe)?\s+create\b",
            r">|\b(?:copy|xcopy|move|copy-item|move-item|out-file|set-content)\b"
            r"…start menu[\\/]programs[\\/]startup",
        ],
    ),
    (
        HIGH,
        N("efface des traces"),
        [
            r"\bwevtutil(?:\.exe)?\s+(?:cl|clear-log)\b",
            r"\bclear-(?:eventlog|history)\b",
            r"\b(?:del|erase|remove-item|ri|rm)\b…\bconsolehost_history\b",
        ],
    ),
    (
        MEDIUM,
        N("lance PowerShell sans fenêtre visible"),
        [rf"{_SHELL}…\s[-/–—]w[a-z]*\s+(?:h[a-z]*|1)\b"],
    ),
    (
        LOW,
        N("ignore la protection de PowerShell contre les scripts inconnus"),
        [
            rf"{_SHELL}…\s[-/–—]e(?:p|x[a-z]*)\s+(?:bypass|unrestricted)\b",
            r"\bset-executionpolicy\b…\b(?:bypass|unrestricted)\b",
        ],
    ),
    (
        MEDIUM,
        N("exécute un programme depuis un dossier temporaire"),
        [
            rf"(?:{_START}(?:&\s{{0,9}})?|\bstart(?:-process)?\s+)[\"']?"
            r"(?:%te?mp%|\$env:te?mp|c:\\windows\\temp"
            r"|[a-z]:\\[^\n\"']{0,260}?\\appdata\\local\\temp)\\[^\s\"']",
        ],
    ),
    (
        MEDIUM,
        N("utilise un programme placé sur une autre machine"),
        [
            r"(?<![\w:\\])\\\\[\w.@-]{1,255}\\[^\n\"']{0,260}?"
            r"\.(?:exe|dll|bat|cmd|ps1|vbs|js|hta|msi|lnk|scr)\b",
        ],
    ),
    (
        LOW,
        N("demande les droits administrateur"),
        [
            r"\bstart-process\b…-verb\s+[\"']?runas\b",
            r"(?:^|[;&|]\s*)runas\s+/",
        ],
    ),
]


def _compiled(rule: str) -> tuple[list[re.Pattern[str]], bool]:
    parts = re.split("[…¶]", rule)
    return [re.compile(part, re.I | re.M) for part in parts], "¶" in rule


_COMPILED = [
    (penalty, reason, [_compiled(rule) for rule in rules])
    for penalty, reason, rules in _RULES
]


def _matches(text: str, parts: list[re.Pattern[str]], anywhere: bool) -> bool:
    """Cherche les morceaux dans l'ordre, en lisant chaque ligne une seule fois."""
    first, *others = parts
    start = 0
    while match := first.search(text, start):
        if not others:
            return True
        end = -1 if anywhere else text.find("\n", match.end())
        end = len(text) if end < 0 else end
        position = match.end()
        for part in others:
            following = part.search(text, position, end)
            if following is None:
                break
            position = following.end()
        else:
            return True
        start = end + 1
        if start > len(text):
            break
    return False


# Noms que personne n'a de raison honnête de couper en morceaux.
_NAMES = re.compile(
    r"\b(?:iex|invoke-(?:expression|webrequest|restmethod)|powershell|pwsh|mshta"
    r"|certutil|bitsadmin|regsvr32|rundll32|download(?:string|data|file)|webclient"
    r"|frombase64string|amsiutils|encodedcommand)\b",
    re.I,
)
_ENCODED = re.compile(
    r"\s[-/–—]e(?:c|n[a-z]*)?\s+[\"']?([a-z0-9+/]{16,}={0,2})"
    r"|frombase64string\(\s*[\"']([a-z0-9+/]{16,}={0,2})[\"']",
    re.I,
)
_MAX_DEPTH = 3
_MAX_ENCODED = 200_000
MASKED = (HIGH, N("cache le nom d'une commande pour ne pas être reconnue"))


def plain(text: str) -> str:
    """Retire ce que Windows ignore : « I`E`X », « m^shta », « 'i'+'ex' »."""
    text = re.sub(r"[`^]\n\s*", " ", text)  # commande sur plusieurs lignes
    text = re.sub(r"(?<=[\w-])[`^](?=[\w-])", "", text)
    text = re.sub(r"(?<![\w`])[`^](?=[a-z])", "", text, flags=re.I)
    text = re.sub(r"(?<=\w)\"\"(?=\w)|(?<=\w)''(?=\w)", "", text)
    return re.sub(r"([\"'])\s*\+\s*\1", "", text)


def _decoded(text: str) -> list[str]:
    """Commandes cachées en base64, telles que PowerShell les lirait."""
    found = []
    for match in list(_ENCODED.finditer(text))[:10]:
        value = (match[1] or match[2])[:_MAX_ENCODED]
        value = value.rstrip("=")
        value = value[: len(value) - (len(value) % 4 == 1)]
        try:
            data = base64.b64decode(value + "=" * (-len(value) % 4))
        except ValueError:
            continue
        # PowerShell écrit chaque lettre sur deux octets.
        wide = data[1::2].count(0) * 2 > len(data) // 2
        found.append(data.decode("utf-16-le" if wide else "utf-8", errors="replace"))
    return found


def check(text: str, depth: int = 0) -> list[tuple[int, str]]:
    simple = plain(text)
    found = [
        (penalty, reason)
        for penalty, reason, rules in _COMPILED
        if any(_matches(simple, parts, anywhere) for parts, anywhere in rules)
    ]
    count = len(_NAMES.findall(text))
    if len(_NAMES.findall(simple)) > count:
        found.append(MASKED)
    if depth < _MAX_DEPTH:
        for inner in _decoded(simple):
            found += check(inner, depth + 1)
    return found
