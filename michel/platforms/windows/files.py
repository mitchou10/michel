"""Fichiers de Windows : lecture prudente et quarantaine."""

import errno
import ntpath
import os
import re
from pathlib import Path

from michel.i18n import t
from michel.platforms.windows.api import NUMBER, Handle, failure, library

ZONE = "Zone.Identifier"
MAX_NOTE = 65_536
_DOWNLOADED = b"[ZoneTransfer]\r\nZoneId=3\r\n"
_HEAD = b"Michel, quarantaine 1\n"
_BLOCK = 1024 * 1024
_FLIP = bytes(255 - n for n in range(256))
_READ, _SHARE, _EXISTING = 0x8000_0000, 0x1 | 0x4, 3
_NOT_A_LINK, _FOLDERS = 0x0020_0000, 0x0200_0000
_DISK = 1


def complete(path: str) -> bool:
    """« C:\\… », sans réseau, sans périphérique ni flux caché derrière un « : »."""
    return bool(re.match(r"[a-zA-Z]:[\\/]", path)) and ":" not in path[2:]


def plain(path: str) -> str:
    return ntpath.normcase(path.removeprefix("\\\\?\\"))


def open_file(path: str) -> int:
    """Refuse un lien, où qu'il soit dans le chemin, et tout ce qui n'est pas un fichier
    du disque : « CON » ou un tube, par exemple.
    """
    import msvcrt

    kernel = library("kernel32")
    handle = kernel.CreateFileW(
        path, _READ, _SHARE, None, _EXISTING, _NOT_A_LINK | _FOLDERS, None
    )
    if handle == Handle.BAD or not handle:
        raise failure()
    try:
        name, size = _buffer(32_768)
        found = kernel.GetFinalPathNameByHandleW(handle, name, size, 0)
        if not 0 < found < 32_768:
            raise failure()
        if kernel.GetFileType(handle) != _DISK or plain(name.value) != plain(path):
            raise OSError(errno.ELOOP, t("ce n'est pas un fichier ordinaire"))
        return getattr(msvcrt, "open_osfhandle")(handle, os.O_RDONLY)  # noqa: B009
    except BaseException:
        kernel.CloseHandle(handle)
        raise


def _buffer(size: int):
    import ctypes

    return ctypes.create_unicode_buffer(size), NUMBER(size)


def note(path: Path) -> bytes:
    """Ce que le navigateur a écrit à côté du fichier, sur son origine."""
    try:
        with open(f"{path}:{ZONE}", "rb") as file:
            return file.read(MAX_NOTE)
    except (OSError, ValueError):
        return b""


# Quarantaine. Sous Windows, retirer un droit ne suffit pas : le contenu est inversé,
# octet par octet. Ni Windows ni un double-clic ne peuvent plus l'exécuter ou l'ouvrir.


def isolate(source: Path, target: Path) -> None:
    """Le fichier d'origine n'est supprimé qu'une fois la copie complète."""
    written = False
    try:
        with open(source, "rb") as original, open(target, "xb") as copy:
            written = True
            about = note(source)
            copy.write(_HEAD + len(about).to_bytes(4) + about.translate(_FLIP))
            while block := original.read(_BLOCK):
                copy.write(block.translate(_FLIP))
            copy.flush()
            os.fsync(copy.fileno())
        os.unlink(source)
    except BaseException:
        if written:
            os.unlink(target)
        raise


def release(source: Path, destination: Path) -> None:
    created = False
    try:
        with open(source, "rb") as copy, open(destination, "xb") as original:
            created = True
            if copy.read(len(_HEAD)) != _HEAD:
                raise OSError(errno.EINVAL, t("le fichier isolé est abîmé"))
            size = int.from_bytes(copy.read(4))
            about = copy.read(min(size, MAX_NOTE)).translate(_FLIP)
            while block := copy.read(_BLOCK):
                original.write(block.translate(_FLIP))
            original.flush()
            os.fsync(original.fileno())
        # Avec cette marque, Windows prévient avant de lancer le fichier.
        with open(f"{destination}:{ZONE}", "wb") as mark:
            mark.write(about or _DOWNLOADED)
        os.unlink(source)
    except BaseException:
        if created:
            os.unlink(destination)
        raise
