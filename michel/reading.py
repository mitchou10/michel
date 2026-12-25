"""Lit un fichier demandé par l'IA, sans jamais l'exécuter.

Une IA trompée par ce qu'elle lit pourrait réclamer tes clés : les emplacements
sensibles sont refusés d'office. Rien n'est envoyé ici.
"""

import os
import re
import stat
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path

from michel import origin
from michel.i18n import t
from michel.platforms import system

MAX_READ = 1_000_000
MAX_NAMES = 200
_SENSITIVE = (
    # dossiers, où qu'ils soient dans le chemin
    "*/.ssh/*", "*/.gnupg/*", "*/.aws/*", "*/.azure/*", "*/.kube/*", "*/.docker/*",
    "*/.password-store/*", "*/keyrings/*", "*/kwalletd/*", "*/.mozilla/*",
    "*/.thunderbird/*", "*/snap/firefox/*", "*/snap/chromium/*", "*/snap/thunderbird/*",
    "*/google-chrome*/*", "*/chromium/*", "*/bravesoftware/*", "*/microsoft-edge*/*",
    "*/.config/gh/*", "*/.config/gcloud/*", "*/.config/rclone/*", "*/bitwarden*/*",
    "*/.local/share/michel/*", "*/etc/ssl/private/*", "*/system-connections/*",
    # les mêmes sur macOS, et ce que macOS protège
    "*/library/keychains/*", "*/library/messages/*", "*/library/mail/*",
    "*/library/safari/*", "*/library/cookies/*", "*/library/containers/*",
    "*/library/group containers/*", "*/library/calendars/*", "*/com.apple.tcc/*",
    "*/library/application support/addressbook/*", "*/mobilesync/*",
    "*/application support/google/*", "*/application support/firefox/*",
    "*/application support/thunderbird/*", "*/application support/microsoft edge*/*",
    "*/application support/arc/*", "*/application support/com.operasoftware*/*",
    "*/application support/vivaldi/*", "*/application support/michel/*",
    "*/var/db/dslocal/*",
    # et sur Windows
    "*/ntuser.dat*", "*/windows/system32/config/*", "*/windows/ntds/*",
    "*/microsoft/credentials/*", "*/microsoft/protect/*", "*/microsoft/vault/*",
    "*/google/chrome/*", "*/microsoft/edge/*", "*/mozilla/firefox/*",
    "*/opera software/*", "*/vivaldi/*", "*/thunderbird/profiles/*", "*/gnupg/*",
    "*/github cli/*", "*/gcloud/*", "*/appdata/local/packages/*", "*/unattend.xml",
    "*/microsoft/outlook/*", "*/microsoft/crypto/*", "*/config/regback/*",
    "*/psreadline/*", "*/appdata/local/michel/*",
    "/.vol/*",  # désigne un fichier par son numéro, donc sans son nom
    # fichiers
    "*/.env", "*/.env.*", "*/.netrc", "*/.pgpass", "*/.my.cnf", "*/.npmrc", "*/.pypirc",
    "*/.git-credentials", "*/*_history", "*/id_rsa*", "*/id_ed25519*", "*/id_ecdsa*",
    "*.pem", "*.key", "*.kdbx", "*.p12", "*.pfx", "*.ovpn", "*/cookies*",
    "*/credentials*", "*/etc/shadow*", "*/etc/gshadow*", "*/etc/sudoers*",
    "*/etc/master.passwd*", "*.keychain", "*.keychain-db",
    # mémoire et variables d'un processus
    "/proc/*/environ", "/proc/*/mem", "/proc/*/maps", "/proc/*/fd/*", "/proc/kcore",
)  # fmt: skip


class Refused(Exception):
    pass


def sensitive(path: str) -> bool:
    # La barre finale : un dossier sensible l'est autant que ce qu'il contient.
    value = path.casefold().replace("\\", "/")
    # Windows ouvre le même fichier avec un point, une espace ou « ::$DATA » en plus.
    value = re.sub(r"(?<=[^/:]{2}):[^/]*$", "", value).rstrip("/")
    value = re.sub(r"(?<=[^/. ])[. ]+(?=/|$)", "", value)
    return any(
        fnmatch(value, p) or fnmatch(f"{value}/", p) or fnmatch(value, f"{p}/*")
        for p in _SENSITIVE
    )


def names_secret(command: str) -> bool:
    """La commande cite-t-elle un emplacement sensible ?"""
    words = re.split(r"[\s'\"=<>|;&()`]+", command)
    home = re.compile(r"^(?:~|\$HOME|\$\{HOME\})(?=/)")
    # Une fonction : dans un texte, « \U » de « C:\Users » serait lu comme un code.
    paths = (home.sub(lambda _: str(Path.home()), word) for word in words)
    return any(sensitive(os.path.join(Path.home(), path)) for path in paths if path)


def _listing(path: str) -> str:
    names = []
    with os.scandir(path) as entries:
        for entry in entries:
            if len(names) >= MAX_NAMES:
                names.append("[…]")
                break
            folder = entry.is_dir(follow_symlinks=False)
            names.append(entry.name + ("/" if folder else ""))
    return "\n".join(sorted(names))


def _strings(data: bytes) -> str:
    """Textes lisibles d'un programme compilé, adresses et chemins d'abord."""
    found = dict.fromkeys(m.decode() for m in re.findall(rb"[\x20-\x7e]{8,}", data))
    return "\n".join(sorted(found, key=lambda x: not re.search(r"://|/\w+/|\s-", x)))


def _content(path: str) -> tuple[str, bytes]:
    """(taille et date, début du fichier). N'ouvre que de vrais fichiers."""
    handle = system().open_file(path)
    with os.fdopen(handle, "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise Refused(t("ce n'est pas un fichier ordinaire"))
        data = file.read(MAX_READ)
    moment = datetime.fromtimestamp(info.st_mtime)
    size = max(info.st_size, len(data))  # /proc annonce toujours 0
    return f"{size} octets, modifié le {moment:%Y-%m-%d %H:%M}", data


def read(asked: str) -> str:
    """Une ligne de description, puis le contenu."""
    if not system().reads_files:
        raise Refused(str(system().missing))
    path = os.path.normpath(os.path.expanduser(asked))
    if "\0" in path or not system().complete(path):
        raise Refused(t("il faut un chemin complet"))
    try:
        real = os.path.realpath(path)
        if sensitive(path) or sensitive(real):
            raise Refused(t("cet emplacement contient souvent des secrets"))
        if os.path.isdir(real):
            return f"Dossier {real}\n{_listing(real)}"
        about, data = _content(real)
        source = origin.find([real])[real]
    except OSError as error:
        raise Refused(system().why(error)) from error
    known = "inconnue" if source.kind == "unknown" else source
    title = f"Fichier {real}, {about}, origine : {known}"
    if b"\0" in data[:8192]:
        return f"{title}, programme ou données : textes lisibles\n{_strings(data)}"
    return f"{title}\n{data.decode(errors='replace')}"


def short(path: str) -> str:
    return path.replace(f"{Path.home()}{os.sep}", f"~{os.sep}")
