"""Journal de sécurité : ce que Michel a analysé, demandé, fait et envoyé.

Il reste sur la machine, et Michel ne le relit que pour le montrer. Une ligne de JSON
par entrée, où les secrets reconnus sont masqués. Chacune porte l'empreinte de la
précédente : une ligne changée ou retirée au milieu se voit. Un programme qui a les
droits de l'utilisateur peut quand même réécrire tout le journal, ou en couper la fin.
"""

import hashlib
import json
import os
import shutil
import threading
import time
import traceback
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from michel import __version__
from michel.i18n import t
from michel.models import Event
from michel.platforms import system
from michel.redact import MASK, looks_like_password, redact

DETAILED = 24 * 3600  # secondes : le mode détaillé se coupe tout seul
_MAX_TEXT = 2000
_MAX_CONTENT = 20_000
_PIECES = 10  # un fichier ne dépasse pas ce morceau de la taille permise
_ROOM = 1_000_000  # octets libres à garder sur le disque


@dataclass(frozen=True)
class Problem:
    file: str
    line: int
    kind: str  # changed, missing, unreadable


@dataclass(frozen=True)
class Report:
    entries: int
    problems: tuple[Problem, ...]


@dataclass(frozen=True)
class Content:
    """Ce qu'un export contiendrait."""

    entries: int
    types: dict[str, int]
    detailed: bool  # des contenus gardés par le mode détaillé


def _safe(value: Any) -> Any:
    """Sans secret reconnu, et sans texte interminable."""
    if isinstance(value, str):
        # Masqué avant d'être coupé : la moitié d'une clé ne se reconnaît plus.
        return redact(value)[:_MAX_TEXT]
    if isinstance(value, dict):
        return {_safe(str(name)): _safe(item) for name, item in value.items()}
    if isinstance(value, list | tuple):
        return [_safe(item) for item in value]
    if value is None or isinstance(value, bool | int | float):
        return value
    return _safe(str(value))


def _packed(entry: dict) -> bytes:
    # ASCII seul : ni retour à la ligne, ni caractère qui change le sens de lecture.
    return json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()


def _digest(entry: dict) -> str:
    rest = {name: value for name, value in entry.items() if name != "hash"}
    return hashlib.sha256(_packed(rest)).hexdigest()


def _parsed(line: bytes) -> dict | None:
    try:
        entry = json.loads(line)
    except (ValueError, RecursionError):  # un journal modifié peut tout contenir
        return None
    return entry if isinstance(entry, dict) else None


def _read(data: bytes) -> Iterator[tuple[int, dict | None]]:
    """Chaque ligne et son numéro, ou None si elle est illisible."""
    for number, line in enumerate(data.splitlines(), 1):
        yield number, _parsed(line)


class Journal:
    def __init__(self, folder: Path, load: Callable[[], Any]):
        self.folder = folder
        self.problem = ""  # pourquoi la dernière écriture a échoué
        self.on_problem: Callable[[str], object] = lambda _why: None
        self._load = load
        self._session = uuid.uuid4().hex[:12]
        # Repris plusieurs fois dans un même fil quand les anciens sont retirés.
        self._lock = threading.RLock()
        self._file: Path | None = None  # celui où l'on écrit
        self._number, self._last = 0, ""
        self._opened = False
        self.former = ""  # version de Michel qui a écrit la dernière entrée

    @property
    def enabled(self) -> bool:
        return self._load().journal_enabled

    @property
    def detailed(self) -> bool:
        left = self._load().journal_detailed_until - time.time()
        return 0 < left <= DETAILED

    def files(self) -> list[Path]:
        """Du plus ancien au plus récent."""
        return sorted(self.folder.glob("????-??-??-???.jsonl"))

    def _data(self, path: Path) -> bytes:
        """Jamais pendant une écriture : une ligne à moitié écrite semblerait abîmée."""
        with self._lock:
            return path.read_bytes()

    def _since(self, first: date | None) -> list[Path]:
        """Les fichiers à partir de ce jour."""
        with self._lock:
            files = self.files()
        return [p for p in files if not first or p.name[:10] >= first.isoformat()]

    # Écrire

    def write(
        self,
        kind: str,
        what: str,
        /,
        *,
        security: bool = False,
        content: str | None = None,
        force: bool = False,
        **facts: Any,
    ) -> bool:
        """False si une trace manque. `force` : même si le journal vient d'être coupé.

        `content` : un texte privé, dont seule la taille est notée hors mode détaillé.
        """
        if not (force or self.enabled):
            return True
        if content is not None:
            facts.update(self._content(content))
        try:
            with self._lock:
                self._open()
                self._add(kind, what, security, facts)
        except OSError as error:
            self._failed(error)
            return False
        self.problem = ""
        return True

    def ready(self) -> bool:
        """Une action laisserait-elle une trace ?"""
        if not self.enabled:
            return True
        try:
            with self._lock:
                self._open()
                if shutil.disk_usage(self.folder).free < _ROOM:
                    raise OSError(t("plus de place sur le disque"))
                path = self._target()
                os.close(self._handle(path))
                self._file = path
        except OSError as error:
            self._failed(error)
            return False
        self.problem = ""
        return True

    def _failed(self, error: OSError) -> None:
        new = not self.problem
        self.problem = error.strerror or str(error)
        if new:
            self.on_problem(self.problem)

    def _content(self, text: str) -> dict:
        if looks_like_password(text):
            return {"content": MASK}
        facts: dict = {"length": len(text)}
        if self.detailed:
            facts["content"] = _Long(redact(text)[:_MAX_CONTENT])
        return facts

    def _open(self) -> None:
        """Reprend la suite du journal d'avant."""
        if self._opened:
            return
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        known = self.files()
        if known and known[-1].read_bytes()[-1:] in {b"", b"\n"}:
            self._file = known[-1]  # sinon, un arrêt brutal a coupé sa dernière ligne
        for path in reversed(known):
            entries = [entry for _, entry in _read(path.read_bytes()) if entry]
            if entries:
                latest = entries[-1]
                self._number = int(latest.get("n") or 0)
                self._last = str(latest.get("hash") or "")
                self.former = str(latest.get("version") or "")
                break
        self._opened = True
        self._prune()

    @staticmethod
    def _handle(path: Path) -> int:
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        return os.open(path, flags, 0o600)

    def _limit(self) -> int:
        return max(1, self._load().journal_size) * 1_000_000

    def _days(self) -> int:
        return min(3650, max(1, self._load().journal_days))

    def _target(self) -> Path:
        """Le fichier du jour, ou le suivant s'il est trop gros."""
        today = datetime.now().strftime("%Y-%m-%d")
        if self._file and self._file.name[:10] >= today:
            try:
                if self._file.stat().st_size < self._limit() // _PIECES:
                    return self._file
            except FileNotFoundError:
                pass  # retiré par quelqu'un : la vérification le dira
        known = self.files()
        latest = known[-1].name if known else ""
        # Une horloge qui recule ne doit pas mélanger l'ordre des fichiers.
        day = max(today, latest[:10])
        number = int(latest[11:14]) + 1 if latest[:10] == day else 1
        return self.folder / f"{day}-{number:03d}.jsonl"

    def _add(self, kind: str, what: str, security: bool, facts: dict) -> None:
        path = self._target()
        entry = {
            **{name: _kept(value) for name, value in facts.items()},
            "n": self._number + 1,
            "when": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "version": __version__,
            "system": system().name,
            "session": self._session,
            "type": kind,
            "what": what,
            "security": security,
            "previous": self._last,
        }
        entry["hash"] = _digest(entry)
        line = _packed(entry) + b"\n"
        handle = self._handle(path)
        try:
            written = os.write(handle, line)
        finally:
            os.close(handle)
        if written != len(line):
            self._file = None  # la suite va dans un autre fichier
            raise OSError(t("plus de place sur le disque"))
        new = path != self._file
        self._file = path
        self._number, self._last = self._number + 1, entry["hash"]
        if new:
            self._prune()

    # Limiter

    def _prune(self) -> None:
        """Retire les plus anciens, et le note."""
        known = self.files()
        oldest = datetime.now() - timedelta(days=self._days())
        sizes = {path: path.stat().st_size for path in known}
        removed = []
        # Jamais le dernier, dont la suite dépend.
        for path in known[:-1]:
            old = path.name[:10] < oldest.strftime("%Y-%m-%d")
            if not old and sum(sizes.values()) <= self._limit():
                break
            removed.append(path)
            del sizes[path]
        if not removed:
            return
        ends = [entry for _, entry in _read(removed[-1].read_bytes()) if entry]
        for path in removed:
            path.unlink()
        self._add(
            "app",
            "log-shortened",
            False,
            {
                "files": [path.name for path in removed],
                "last": ends[-1].get("hash") if ends else "",
            },
        )

    def delete(self) -> None:
        """À n'appeler qu'après un accord. Le nouveau journal commence par le dire."""
        with self._lock:
            self._open()
            entries = self._number
            for path in self.files():
                path.unlink()
            self._file, self._number, self._last = None, 0, ""
            self._add("app", "log-deleted", True, {"entries": entries})

    # Vérifier

    def check(self) -> Report:
        """Peut être long : à appeler hors du fil GTK."""
        count, problems, removed = 0, [], {""}
        first: tuple[str, str] | None = None
        previous = None
        with self._lock:
            files = self.files()
            if self._file and self._file not in files:
                problems.append(Problem(self._file.name, 0, "missing"))
        for path in files:
            for number, entry in _read(self._data(path)):
                if entry is None:
                    problems.append(Problem(path.name, number, "unreadable"))
                    continue
                count += 1
                if entry.get("hash") != _digest(entry):
                    problems.append(Problem(path.name, number, "changed"))
                if first is None:
                    first = path.name, str(entry.get("previous"))
                elif entry.get("previous") != previous:
                    problems.append(Problem(path.name, number, "missing"))
                if entry.get("what") == "log-shortened":
                    removed.add(str(entry.get("last")))
                previous = entry.get("hash")
        # Un début absent est normal si Michel l'a retiré lui-même.
        if first and first[1] not in removed:
            problems.insert(0, Problem(first[0], 1, "missing"))
        return Report(count, tuple(problems))

    # Relire, pour montrer. Tout est à appeler hors du fil GTK.

    def search(
        self,
        wanted: Callable[[dict], bool],
        limit: int,
        first: date | None = None,
        needle: bytes = b"",
    ) -> tuple[list[dict], bool]:
        """Les plus récentes d'abord, et s'il en reste.

        `needle` : ce que la ligne contient forcément, pour ne pas toutes les décoder.
        """
        found: list[dict] = []
        for path in reversed(self._since(first)):
            try:
                lines = self._data(path).splitlines()
            except FileNotFoundError:
                continue  # trop ancien, retiré entre-temps
            for line in reversed(lines):
                if needle not in line:
                    continue
                entry = _parsed(line)
                if entry is None or not wanted(entry):
                    continue
                if len(found) == limit:
                    return found, True
                found.append(entry)
        return found, False

    def story(self, entry: dict, limit: int = 100) -> list[dict]:
        """Ce qui concerne le même élément, ou le même envoi, dans l'ordre."""
        session = entry.get("session")
        keys = [name for name in ("item", "call") if entry.get(name) is not None]
        if not session or not keys:
            return []

        def same(other: dict) -> bool:
            return other.get("session") == session and any(
                other.get(name) == entry[name] for name in keys
            )

        found, _ = self.search(same, limit, needle=json.dumps(session).encode())
        return found[::-1]

    def content(self, first: date | None = None) -> Content:
        types: dict[str, int] = {}
        detailed = False
        for path in self._since(first):
            for _, entry in _read(self._data(path)):
                kind = str(entry.get("type")) if entry else ""
                types[kind] = types.get(kind, 0) + 1
                detailed |= bool(entry and entry.get("content") not in (None, MASK))
        return Content(sum(types.values()), types, detailed)

    def export(self, target: Path, first: date | None = None) -> int:
        """Copie les lignes telles quelles : leurs empreintes restent vérifiables."""
        if target.resolve().parent == self.folder.resolve():
            raise OSError(t("choisis un autre dossier que celui du journal"))
        draft = target.with_name(f".{target.name}.{uuid.uuid4().hex[:8]}")
        count = 0
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
            with open(os.open(draft, flags, 0o600), "wb") as file:
                for path in self._since(first):
                    lines = self._data(path).splitlines()
                    count += len(lines)
                    file.writelines(line + b"\n" for line in lines)
            draft.replace(target)
        finally:
            draft.unlink(missing_ok=True)
        since = first.isoformat() if first else ""
        self.write(
            "app",
            "log-exported",
            security=True,
            path=target,
            entries=count,
            since=since,
        )
        return count


class _Long(str):
    """Un contenu déjà masqué, qui peut dépasser la longueur habituelle."""


def _kept(value: Any) -> Any:
    return str(value) if isinstance(value, _Long) else _safe(value)


# Celui de l'application. Sans elle, dans les essais par exemple, rien n'est noté.

_current: Journal | None = None


def start(folder: Path, load: Callable[[], Any]) -> Journal:
    global _current
    _current = Journal(folder, load)
    return _current


def write(kind: str, what: str, /, **facts: Any) -> bool:
    return _current.write(kind, what, **facts) if _current else True


def ready() -> bool:
    return _current.ready() if _current else True


def problem() -> str:
    return _current.problem if _current else ""


def about(event: Event) -> dict:
    """Ce qu'on garde d'un élément analysé. `item` relie toutes ses entrées."""
    facts = {
        "item": event.id,
        "kind": event.kind,
        "score": event.trust,
        "verdict": event.level,
        "reasons": event.reasons,
        "origin": event.origin,
        "site": event.site,
        "digest": event.digest,
        "pid": event.pid or None,
        "rules_score": event.rules_trust,
        "ai_score": event.ai_trust,
    }
    # Un score de 0 compte : seul ce qui est vide est retiré.
    facts = {name: value for name, value in facts.items() if value not in ("", None)}
    if event.kind == "presse-papier":
        facts["content"] = event.subject
    elif looks_like_password(event.subject):
        facts["target"] = MASK
    else:
        facts["target"] = event.subject
    return facts


def consent(question: str, answer: str, how: str, **facts: Any) -> None:
    """`answer` : yes, no, closed. `how` : click, typed, session."""
    risky = answer == "yes" and facts.get("verdict") in {"douteux", "dangereux"}
    write(
        "consent",
        answer,
        security=risky or how == "session",
        question=question,
        how=how,
        **facts,
    )


def crashed(kind: type[BaseException], error: BaseException, trace: Any) -> None:
    """Une erreur que rien n'a prévue. Le texte d'une erreur peut être privé."""
    places = [
        f"{Path(frame.filename).name}:{frame.lineno} {frame.name}"
        for frame in traceback.extract_tb(trace)[-12:]
    ]
    write("app", "error", error=kind.__name__, places=places, content=str(error))
