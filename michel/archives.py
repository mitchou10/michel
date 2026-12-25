"""Regarde dans une archive, en mémoire : rien n'est extrait sur le disque.

Une archive piégée peut enfler sans fin : tout ce qui est lu a une limite.
"""

import io
import lzma
import tarfile
import zipfile
import zlib
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import IO

from michel.i18n import N
from michel.rules import (
    HIGH,
    LOW,
    MEDIUM,
    PROGRAMS,
    SCRIPTS,
    Finding,
    check_text,
    script_text,
)

MAX_MEMBERS = 5000
MAX_SCRIPT = 200_000  # octets lus par script
MAX_SCRIPTS = 300
MAX_UNPACKED = 300_000_000  # octets décompressés pour parcourir l'archive
MAX_CONTROL = 20_000_000

_TAR = (b"\x1f\x8b", b"BZh", b"\xfd7zXZ\0", b"\x28\xb5\x2f\xfd")
_CLOSED = (b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a\x07")
_INSTALL = {"preinst", "postinst", "prerm", "postrm", "config"}
_ERRORS = (
    tarfile.TarError,
    zipfile.BadZipFile,
    NotImplementedError,
    RuntimeError,
    ValueError,
    EOFError,
    zlib.error,
    lzma.LZMAError,
    OSError,
)

_PARTIAL = N("archive lue en partie seulement")
_UNREADABLE = N("archive illisible")


class _Report:
    """Signes trouvés, et le fichier de l'archive qui porte le plus grave."""

    def __init__(self) -> None:
        self.found: list[Finding] = []
        self.inside = ""
        self._worst = 0
        self._reason = ""
        self._scripts = 0

    def name(self, name: str) -> None:
        if name.startswith("/") or ".." in name.split("/"):
            self.found.append((HIGH, N("l'archive écrirait en dehors de son dossier")))
        if name.endswith("vbaProject.bin"):
            self.found.append((MEDIUM, N("document contenant des macros")))
        if PurePosixPath(name).suffix.lower() in PROGRAMS:
            self.found.append((MEDIUM, N("archive contenant un programme")))

    def content(self, name: str, file: IO[bytes], install: bool = False) -> None:
        start = file.read(4)
        if start.startswith((b"\x7fELF", b"MZ")):
            self.found.append((MEDIUM, N("archive contenant un programme")))
            return
        suffix = PurePosixPath(name).suffix.lower()
        if not (start.startswith(b"#!") or suffix in SCRIPTS or install):
            return
        self._scripts += 1
        if self._scripts > MAX_SCRIPTS:
            self.found.append((LOW, _PARTIAL))
            return
        text = script_text(start + file.read(MAX_SCRIPT))
        # Un paquet a le droit de s'installer : seul le plus grave y est anormal.
        # Un gros projet contient beaucoup de scripts : seul le pire signe compte,
        # sinon la somme rendrait toute archive dangereuse.
        worst = max(check_text(text), default=(0, ""))
        if worst[0] >= (HIGH if install else MEDIUM) and worst[0] > self._worst:
            self._worst, self.inside = worst[0], name
            self._reason = worst[1]

    def close(self) -> tuple[list[Finding], str]:
        if self._worst:
            self.found.append((self._worst, self._reason))
        return self.found, self.inside


def _zip(path: Path, report: _Report) -> None:
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        if len(entries) > MAX_MEMBERS:
            report.found.append((LOW, _PARTIAL))
        for entry in entries[:MAX_MEMBERS]:
            report.name(entry.filename)
            if entry.flag_bits & 1:
                report.found.append(
                    (MEDIUM, N("archive chiffrée : contenu non vérifiable"))
                )
            elif not entry.is_dir():
                with archive.open(entry) as file:
                    report.content(entry.filename, file)


def _tar(source: IO[bytes], report: _Report, install: bool = False) -> None:
    # Lecture en flux : jamais plus loin que ce qui a été demandé.
    with tarfile.open(fileobj=source, mode="r|*") as archive:
        for number, member in enumerate(archive):
            report.name(member.name)
            file = archive.extractfile(member) if member.isreg() else None
            if file:
                script = PurePosixPath(member.name).name in _INSTALL
                report.content(member.name, file, install and script)
            end = member.offset_data + member.size
            if end > MAX_UNPACKED or number >= MAX_MEMBERS:
                report.found.append((LOW, _PARTIAL))
                return


def _members(file: IO[bytes]) -> Iterator[tuple[str, int]]:
    """Fichiers d'une archive `ar`, le format des paquets .deb."""
    file.seek(8)
    while len(header := file.read(60)) == 60:
        name, size = header[:16].decode("ascii", "replace"), int(header[48:58])
        start = file.tell()
        yield name.strip().rstrip("/"), size
        file.seek(start + size + size % 2)


def _deb(file: IO[bytes], report: _Report) -> None:
    """Les scripts lancés en administrateur à l'installation."""
    for name, size in _members(file):
        if name.startswith("control.tar"):
            if size > MAX_CONTROL:
                break
            _tar(io.BytesIO(file.read(size)), report, install=True)
            return
    raise ValueError("pas de control.tar")


def inspect(path: Path) -> tuple[list[Finding], str]:
    """(signes, fichier en cause). Rien si ce n'est pas une archive."""
    report = _Report()
    with path.open("rb") as file:
        start = file.read(265)
        file.seek(0)
        try:
            if start.startswith(b"PK\x03\x04"):
                _zip(path, report)
            elif start.startswith(b"!<arch>\n"):
                _deb(file, report)
            elif start.startswith(_CLOSED):
                report.found.append(
                    (MEDIUM, N("archive que Michel ne sait pas ouvrir"))
                )
            elif start.startswith(_TAR) or start[257:262] == b"ustar":
                _tar(file, report)
        except _ERRORS:
            # Un simple fichier compressé, comme un journal, n'est pas une archive.
            named = ".tar" in path.name.lower() or path.suffix.lower() in {
                ".zip", ".tgz", ".tbz2", ".txz", ".deb",
            }  # fmt: skip
            if named or report.found:
                report.found.append((LOW, _UNREADABLE))
    return report.close()
