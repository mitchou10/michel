"""Analyse locale par règles. Rien n'est exécuté, extrait ni envoyé sur le réseau."""

import hashlib
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit

from michel.i18n import N, t
from michel.platforms import system
from michel.render import clean

LOW, MEDIUM, HIGH, CRITICAL = 10, 35, 65, 90
MAX_CONTENT = 1_000_000

_SH = r"(?:\S*/)?(?:(?:ba|z|da|k|fi)?sh|python[\d.]*|perl|ruby|node)\b"
_KEYS = (
    r"(?:\.ssh/id_|\.aws/credentials|\.gnupg|/etc/shadow|\.netrc|logins\.json|"
    r"key4\.db|wallet\.dat|\.kube/config)"
)
_SEND = r"\b(?:curl|wget|nc|ncat|scp|rsync|sftp|ftp|socat)\b"
_SUDO = r"(?:sudo\s+(?:-\S+\s+)*)?"

# Ce que chaque règle sait lire. Un système choisit ses groupes dans `rule_sets`.
SHARED, SHELL, LINUX, WINDOWS = "commun", "shell", "linux", "windows"

_RULES = [
    (
        SHELL,
        HIGH,
        rf"\b(?:curl|wget)\b[^;&\n]*\|\s*{_SUDO}{_SH}(?!\s+-(?:m|c)\b)"
        r"|\b(?:(?:ba|z|da)?sh|source|eval)\s+(?:-c\s+)?[\"']?(?:<\(|\$\()\s*"
        r"(?:curl|wget)\b",
        N("exécute directement un script venu d'internet, sans pouvoir le relire"),
    ),
    (
        SHELL,
        CRITICAL,
        rf"\b(?:base64\s+(?:-d|--decode)|xxd\s+-r)\b[^|\n]*\|\s*{_SUDO}{_SH}",
        N("décode un contenu masqué puis l'exécute"),
    ),
    (
        SHELL,
        CRITICAL,
        r"/dev/(?:tcp|udp)/[\w.$-]+/"
        r"|\b(?:nc|ncat|netcat)\b[^|;\n]*\s-[a-z]*[ec]\s+\S*sh\b"
        r"|\bmkfifo\b.*\b(?:nc|ncat)\b",
        N("ouvre un accès à distance vers ta machine"),
    ),
    (
        SHELL,
        CRITICAL,
        r"\brm\s+(?=[^;&|\n]*(?:\s|^)?(?:-[a-zA-Z]*[rR]|--recursive))(?:-\S+\s+)+"
        r"[\"']?(?:/\*?|~/?\*?|\$\{?HOME\}?/?\*?"
        r"|/(?:etc|usr|bin|boot|lib|var|home)/?\*?)[\"']?(?=[\s;|&]|$)",
        N("supprime tout le système ou ton dossier personnel"),
    ),
    (
        SHELL,
        CRITICAL,
        r"\bdd\b[^;\n]*\bof=/dev/(?:sd|nvme|vd|mmcblk)|\bmkfs(?:\.\w+)?\s"
        r"|>\s*/dev/(?:sd[a-z]|nvme)",
        N("écrit directement sur un disque : les données peuvent être perdues"),
    ),
    (
        SHELL,
        CRITICAL,
        r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}",
        N("sature la machine (fork bomb)"),
    ),
    (
        SHELL,
        CRITICAL,
        rf"{_KEYS}[^\n;]*\|\s*{_SEND}|{_SEND}[^\n;|]*{_KEYS}",
        N("envoie des clés ou mots de passe vers l'extérieur"),
    ),
    (SHARED, MEDIUM, _KEYS, N("accède à des clés ou à des mots de passe")),
    (
        SHELL,
        MEDIUM,
        r"(?:>>?|\btee\s+(?:-a\s+)?)\s*\S*(?:authorized_keys|\.bashrc|\.zshrc"
        r"|\.profile|/etc/cron|\.config/autostart|systemd/)|\bcrontab\s+-(?:\s|$)",
        N("s'installe pour se relancer automatiquement"),
    ),
    (
        SHELL,
        HIGH,
        r"\bhistory\s+-c\b|\bunset\s+HISTFILE\b"
        r"|\b(?:shred|rm)\b[^;\n]*(?:_history\b|/var/log/)",
        N("efface des traces"),
    ),
    (
        LINUX,
        HIGH,
        r"\bufw\s+disable\b|\bsetenforce\s+0\b|\biptables\s+-F\b"
        r"|\bsystemctl\s+[^;\n]*\b(?:stop|disable|mask)\b[^;\n]*"
        r"\b(?:ufw|apparmor|auditd|clamav)",
        N("désactive une protection du système"),
    ),
    (
        SHELL,
        MEDIUM,
        r"\bchmod\s+(?:-\S+\s+)*(?:0?777|a\+rwx)\b",
        N("rend des fichiers modifiables par tout le monde"),
    ),
    (
        SHELL,
        MEDIUM,
        rf"(?:^|[;&|]\s*){_SUDO}(?:/tmp|/dev/shm|/var/tmp)/\S+",
        N("exécute un programme depuis un dossier temporaire"),
    ),
    (
        SHARED,
        CRITICAL,
        r"\bxmrig\b|stratum\+(?:tcp|ssl)://",
        N("mineur de cryptomonnaie"),
    ),
    (
        WINDOWS,
        HIGH,
        r"(?i)\bpowershell(?:\.exe)?\b[^\n]*\s-e\w*\s+[a-z0-9+/=]{20,}"
        r"|\bmshta(?:\.exe)?\s+https?://",
        N("commande Windows masquée, typique des faux CAPTCHA"),
    ),
    (SHELL, LOW, r"(?:^|[;&|]\s*)sudo\s", N("demande les droits administrateur")),
]
_COMPILED = [(group, p, re.compile(rx, re.M), text) for group, p, rx, text in _RULES]
_URL = re.compile(r"\b(?:https?|ftp)://[^\s\"'<>|)]+", re.I)
_LOCAL = re.compile(r"localhost$|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.")

PROGRAMS = set(
    ".exe .scr .bat .cmd .msi .ps1 .vbs .js .jar .sh .run .appimage .desktop .deb "
    ".rpm .lnk .hta".split()
)
_DOCUMENTS = set(
    ".pdf .doc .docx .xls .xlsx .odt .txt .jpg .jpeg .png .gif .mp3 .mp4 .csv".split()
)
SCRIPTS = {".sh", ".bash", ".py", ".pl", ".rb", ".ps1", ".bat", ".run", ".desktop"}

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
        for group, penalty, pattern, reason in _COMPILED
        if group in groups and pattern.search(text)
    ]
    if clean(text) != text:
        found.append((HIGH, N("contient des caractères invisibles ou de contrôle")))
    return found + check_urls(text)


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def check_file(path: Path) -> list[Finding]:
    mode = path.lstat().st_mode
    if not stat.S_ISREG(mode):
        raise ValueError(t("ce n'est pas un fichier ordinaire"))
    with path.open("rb") as handle:
        content = handle.read(MAX_CONTENT)
    ext = path.suffix.lower()
    program = content.startswith((b"\x7fELF", b"MZ", b"#!"))
    found = []

    if clean(path.name) != path.name:
        found.append((HIGH, N("nom de fichier avec des caractères trompeurs")))
    before = Path(path.stem).suffix.lower()
    if before in _DOCUMENTS and ext in PROGRAMS:
        found.append((HIGH, N("double extension : programme déguisé en document")))
    if program and ext in _DOCUMENTS - {".txt"}:
        found.append((CRITICAL, N("programme déguisé en document ou image")))
    elif content.startswith((b"\x7fELF", b"MZ")):
        found.append((MEDIUM, COMPILED))
    if ext in {".deb", ".rpm"}:
        found.append(
            (MEDIUM, N("paquet qui s'installe avec les droits administrateur"))
        )
    if content.startswith(b"#!") or ext in SCRIPTS:
        found.append((LOW, N("script exécutable")))
        found += check_text(content.decode(errors="replace").replace("Exec=", "\n"))
    if content.startswith(b"%PDF") and re.search(rb"/(?:JavaScript|Launch)\b", content):
        found.append((MEDIUM, N("PDF contenant du code")))
    return found
