"""Analyse locale par règles. Rien n'est exécuté, extrait ni envoyé sur le réseau."""

import hashlib
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit

from michel import windows_rules
from michel.i18n import N, t
from michel.models import CRITICAL, HIGH, LOW, MEDIUM
from michel.patterns import Pattern
from michel.platforms import system
from michel.render import clean

MAX_CONTENT = 1_000_000

_SH = r"(?:[^\s|]*/)?(?:(?:ba|z|da|k|fi)?sh|python[\d.]*|perl|ruby|node)\b"
_KEYS = (
    r"(?:\.ssh/id_|\.aws/credentials|\.gnupg|/etc/shadow|\.netrc|logins\.json|"
    r"Library/Keychains|Cookies\.binarycookies|key4\.db|wallet\.dat|\.kube/config)"
)
_SEND = r"\b(?:curl|wget|nc|ncat|scp|rsync|sftp|ftp|socat)\b"
_SUDO = r"(?:sudo\s+(?:-\S+\s+){0,50})?"
_OSASCRIPT = r"(?:[^\s|]*/)?osascript\b"
_WRITE = r"(?:>>?|\btee\s+(?:-a\s+)?)\s*[^\s>]*"
_ROOT = (
    r"[\"']?(?:/\*?|~/?\*?|\$\{?HOME\}?/?\*?"
    r"|/(?:etc|usr|bin|boot|lib|var|home|Users|System|Library|Applications)/?\*?)"
    r"[\"']?(?=[\s;|&]|$)"
)

# Ce que chaque règle sait lire. Un système choisit ses groupes dans `rule_sets`.
SHARED, SHELL = "commun", "shell"
LINUX, MACOS, WINDOWS = "linux", "macos", "windows"

# Un motif ne doit jamais relire le même texte : voir `patterns.py` pour « ‹;&› ».
_RULES: list[tuple[str, int, list[str], str]] = [
    (
        SHELL,
        HIGH,
        [
            rf"\b(?:curl|wget)\b‹;&›\|\s*{_SUDO}{_SH}(?!\s+-(?:m|c)\b)",
            r"\b(?:(?:ba|z|da)?sh|source|eval)\s+(?:-c\s+)?[\"']?(?:<\(|\$\()\s*"
            r"(?:curl|wget)\b",
        ],
        N("exécute directement un script venu d'internet, sans pouvoir le relire"),
    ),
    (
        SHELL,
        CRITICAL,
        [rf"\b(?:base64\s+(?:-d|--decode)|xxd\s+-r)\b‹|›\|\s*{_SUDO}{_SH}"],
        N("décode un contenu masqué puis l'exécute"),
    ),
    (
        SHELL,
        CRITICAL,
        [
            r"/dev/(?:tcp|udp)/[\w.$-]+/",
            r"\b(?:nc|ncat|netcat)\b‹|;›\s-[a-z]*[ec]\s+\S*sh\b",
            r"\bmkfifo\b…\b(?:nc|ncat)\b",
        ],
        N("ouvre un accès à distance vers ta machine"),
    ),
    (
        SHELL,
        CRITICAL,
        [
            r"\brm\s+(?=(?:-\S+\s+){0,50}?(?:-[a-zA-Z]*[rR]|--recursive))"
            rf"(?:-\S+\s+){{1,50}}{_ROOT}",
            # `rm` accepte aussi ses options après le dossier.
            rf"\brm\s+(?:-\S+\s+){{1,50}}{_ROOT}‹;&|›\s(?:-[a-zA-Z]*[rR]|--recursive)",
        ],
        N("supprime tout le système ou ton dossier personnel"),
    ),
    (
        SHELL,
        CRITICAL,
        [
            r"\bdd\b‹;›\bof=/dev/(?:sd|nvme|vd|mmcblk)",
            r"\bmkfs(?:\.\w+)?\s|>\s*/dev/(?:sd[a-z]|nvme)",
        ],
        N("écrit directement sur un disque : les données peuvent être perdues"),
    ),
    (
        SHELL,
        CRITICAL,
        [r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}"],
        N("sature la machine (fork bomb)"),
    ),
    (
        SHELL,
        CRITICAL,
        [rf"{_KEYS}‹;›\|\s*{_SEND}", rf"{_SEND}‹;|›{_KEYS}"],
        N("envoie des clés ou mots de passe vers l'extérieur"),
    ),
    (SHARED, MEDIUM, [_KEYS], N("accède à des clés ou à des mots de passe")),
    (
        SHELL,
        MEDIUM,
        [
            rf"{_WRITE}(?:authorized_keys|\.bashrc|\.zshrc"
            r"|\.zshenv|\.zprofile|\.bash_profile|\.profile|/etc/cron"
            r"|\.config/autostart|systemd/)",
            r"\bcrontab\s+-(?:\s|$)",
        ],
        N("s'installe pour se relancer automatiquement"),
    ),
    (
        SHELL,
        HIGH,
        [
            r"\bhistory\s+-c\b|\bunset\s+HISTFILE\b",
            r"\b(?:shred|rm)\b‹;›(?:_history\b|/var/log/)",
        ],
        N("efface des traces"),
    ),
    (
        LINUX,
        HIGH,
        [
            r"\bufw\s+disable\b|\bsetenforce\s+0\b|\biptables\s+-F\b",
            r"\bsystemctl\s+‹;›\b(?:stop|disable|mask)\b"
            r"‹;›\b(?:ufw|apparmor|auditd|clamav)",
        ],
        N("désactive une protection du système"),
    ),
    (
        SHELL,
        MEDIUM,
        [r"\bchmod\s+(?:-\S+\s+){0,50}(?:0?777|a\+rwx)\b"],
        N("rend des fichiers modifiables par tout le monde"),
    ),
    (
        SHELL,
        MEDIUM,
        [
            rf"(?:^|[;&|]\s*){_SUDO}"
            r"(?:(?:/private)?(?:/tmp|/var/tmp)|/dev/shm)/\S"
        ],
        N("exécute un programme depuis un dossier temporaire"),
    ),
    (
        SHARED,
        CRITICAL,
        [r"\bxmrig\b|stratum\+(?:tcp|ssl)://"],
        N("mineur de cryptomonnaie"),
    ),
    (
        MACOS,
        HIGH,
        [rf"\b(?:curl|wget)\b‹;&›\|\s*{_SUDO}{_OSASCRIPT}"],
        N("exécute directement un script venu d'internet, sans pouvoir le relire"),
    ),
    (
        MACOS,
        CRITICAL,
        [rf"\bbase64\s+-D\b‹|›\|\s*{_SUDO}(?:{_SH}|{_OSASCRIPT})"],
        N("décode un contenu masqué puis l'exécute"),
    ),
    (
        MACOS,
        CRITICAL,
        [
            r"\bdd\b‹;›\bof=/dev/r?disk\d",
            r">\s*/dev/r?disk\d"
            r"|\bdiskutil\s+(?:\w+\s+)?"
            r"(?:erase|zero|random|secureErase|partition|delete)",
        ],
        N("écrit directement sur un disque : les données peuvent être perdues"),
    ),
    (
        MACOS,
        HIGH,
        [r"\bosascript\b¶\bhidden\s+answer\b"],
        N("affiche une fausse demande de mot de passe"),
    ),
    (
        MACOS,
        MEDIUM,
        [r"\bosascript\b¶\b(?:do\s+shell\s+script|administrator\s+privileges)\b"],
        N("lance une autre commande à travers AppleScript"),
    ),
    (
        MACOS,
        HIGH,
        [
            r"\bxattr\s+(?:-[a-z]+\s+){0,50}-(?:[a-z]{0,20}c[a-z]{0,20}"
            r"|[a-z]{0,20}d[a-z]{0,20}\s+com\.apple\.quarantine)\b"
        ],
        N("retire le contrôle de macOS sur un fichier téléchargé"),
    ),
    (
        MACOS,
        HIGH,
        [
            r"\bspctl\s+‹;›--(?:master-disable|global-disable|add)\b",
            r"\bcsrutil\s+(?:authenticated-root\s+)?disable\b|\bfdesetup\s+disable\b"
            r"|\bpfctl\s+-d\b",
            r"\bsocketfilterfw\s+‹;›--setglobalstate\s+off\b",
        ],
        N("désactive une protection du système"),
    ),
    (
        MACOS,
        HIGH,
        [
            r"\bsecurity\s+(?:dump-keychain|export)\b",
            r"\bsecurity\s+find-(?:generic|internet)-password\b‹;|›\s-[a-z]*[wg]\b",
        ],
        N("lit les mots de passe du Trousseau"),
    ),
    (
        MACOS,
        MEDIUM,
        [
            rf"{_WRITE}/Launch(?:Agents|Daemons)/",
            # La destination seulement : copier depuis ce dossier n'installe rien.
            r"\b(?:cp|mv|ln|install)\s‹;|&›\s\S*/Launch(?:Agents|Daemons)"
            r"(?:/\S{0,1000})?[\"']?\s*(?:$|[;|&])",
            r"\blaunchctl\s+(?:load|bootstrap|submit|enable)\b",
        ],
        N("s'installe pour se relancer automatiquement"),
    ),
    (SHELL, LOW, [r"(?:^|[;&|]\s*)sudo\s"], N("demande les droits administrateur")),
]
_COMPILED = [
    (group, penalty, [Pattern(rule, re.M) for rule in rules], reason)
    for group, penalty, rules, reason in _RULES
]
_URL = re.compile(r"\b(?:https?|ftp)://[^\s\"'<>|)]+", re.I)
_LOCAL = re.compile(r"localhost$|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.")

PROGRAMS = set(
    ".exe .scr .bat .cmd .msi .ps1 .vbs .js .jar .sh .run .appimage .desktop .deb "
    ".rpm .lnk .hta .pkg .dmg .command .scpt .vbe .jse .wsf .wsh .cpl .pif .reg "
    ".chm .msix .appx .appinstaller".split()
)
_DOCUMENTS = set(
    ".pdf .doc .docx .xls .xlsx .odt .txt .jpg .jpeg .png .gif .mp3 .mp4 .csv".split()
)
SCRIPTS = set(
    ".sh .bash .zsh .command .py .pl .rb .ps1 .psm1 .bat .cmd .vbs .hta .run "
    ".desktop".split()
)

Finding = tuple[int, str]
COMPILED = N("programme exécutable, contenu non vérifiable ici")


def check_urls(text: str) -> list[Finding]:
    found = []
    for url in _URL.findall(text)[:50]:
        try:
            parts = urlsplit(url)
            host = parts.hostname or ""
        except ValueError:
            found.append((LOW, N("adresse web malformée")))
            continue
        if _LOCAL.match(host):
            continue
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}|[0-9a-f]*:[0-9a-f:.]+", host):
            found.append((MEDIUM, N("adresse web pointant vers une IP brute")))
        if "xn--" in host or not host.isascii():
            found.append((MEDIUM, N("nom de domaine pouvant en imiter un autre")))
        if "@" in parts.netloc:
            found.append((MEDIUM, N("adresse web trompeuse (contient « @ »)")))
        if parts.scheme.lower() == "http":
            found.append((LOW, N("connexion non chiffrée (http)")))
    return found


def check_text(text: str) -> list[Finding]:
    """Règles pour une commande, un script ou un contenu du presse-papier."""
    text = re.sub(r"\\\n\s*", " ", text.replace("\r\n", "\n"))
    groups = system().rule_sets
    found = [
        (penalty, reason)
        for group, penalty, patterns, reason in _COMPILED
        if group in groups and any(pattern.search(text) for pattern in patterns)
    ]
    if WINDOWS in groups:
        found += windows_rules.check(text)
    if clean(text) != text:
        found.append((HIGH, N("contient des caractères invisibles ou de contrôle")))
    return found + check_urls(text)


def script_text(content: bytes) -> str:
    """Windows enregistre souvent ses scripts en UTF-16, avec une marque au début."""
    for mark, name in (
        (b"\xff\xfe", "utf-16-le"),
        (b"\xfe\xff", "utf-16-be"),
        (b"\xef\xbb\xbf", "utf-8"),
    ):
        if content.startswith(mark):
            return content[len(mark) :].decode(name, errors="replace")
    return content.decode(errors="replace")


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _compiled(content: bytes) -> bool:
    """Programme de Linux, de Windows ou de macOS."""
    if content[:4] in {b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"}:
        # Même début qu'une classe Java, dont la version dépasse toujours 44.
        return 0 < int.from_bytes(content[4:8]) < 45
    return content.startswith(
        (b"\x7fELF", b"MZ", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe")
    )


def check_file(path: Path) -> list[Finding]:
    mode = path.lstat().st_mode
    if not stat.S_ISREG(mode):
        raise ValueError(t("ce n'est pas un fichier ordinaire"))
    with path.open("rb") as handle:
        content = handle.read(MAX_CONTENT)
    ext = path.suffix.lower()
    compiled = _compiled(content)
    program = compiled or content.startswith(b"#!")
    found = []

    if clean(path.name) != path.name:
        found.append((HIGH, N("nom de fichier avec des caractères trompeurs")))
    before = Path(path.stem).suffix.lower()
    if before in _DOCUMENTS and ext in PROGRAMS:
        found.append((HIGH, N("double extension : programme déguisé en document")))
    if program and ext in _DOCUMENTS - {".txt"}:
        found.append((CRITICAL, N("programme déguisé en document ou image")))
    elif compiled:
        found.append((MEDIUM, COMPILED))
    if ext in {".deb", ".rpm", ".pkg"}:
        found.append(
            (MEDIUM, N("paquet qui s'installe avec les droits administrateur"))
        )
    if content.startswith(b"#!") or ext in SCRIPTS:
        found.append((LOW, N("script exécutable")))
        found += check_text(script_text(content).replace("Exec=", "\n"))
    if content.startswith(b"%PDF") and re.search(rb"/(?:JavaScript|Launch)\b", content):
        found.append((MEDIUM, N("PDF contenant du code")))
    return found
