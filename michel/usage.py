"""Compte les tokens par jour et par modèle. Aucun texte n'est conservé."""

import json
import os
import threading
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from michel.processes import PROC, stat_fields

_KEYS = ("requests", "sent", "received", "unknown")


@dataclass(frozen=True)
class Total:
    requests: int = 0
    sent: int = 0
    received: int = 0
    unknown: int = 0  # appels dont le service n'a pas donné le compte

    @property
    def tokens(self) -> int:
        return self.sent + self.received


def _count(value) -> int:
    valid = isinstance(value, int) and not isinstance(value, bool) and value >= 0
    return value if valid else 0


class Usage:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def _load(self) -> dict[str, dict[str, dict[str, int]]]:
        """{jour: {modèle: compteurs}}, en ignorant ce qui est illisible."""
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        days = {}
        for day, models in data.items() if isinstance(data, dict) else ():
            if isinstance(models, dict):
                days[day] = {
                    model: {key: _count(row.get(key)) for key in _KEYS}
                    for model, row in models.items()
                    if isinstance(row, dict)
                }
        return days

    def record(self, model: str, usage: object, today: date | None = None) -> None:
        """`usage` est le champ du même nom dans la réponse du service."""
        fields = usage if isinstance(usage, dict) else {}
        sent = _count(fields.get("prompt_tokens"))
        received = _count(fields.get("completion_tokens"))
        added = (1, sent, received, int(not sent + received))
        with self._lock:
            days = self._load()
            models = days.setdefault((today or date.today()).isoformat(), {})
            row = models.setdefault(model, dict.fromkeys(_KEYS, 0))
            for key, value in zip(_KEYS, added, strict=True):
                row[key] += value
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(days))
            temporary.chmod(0o600)
            temporary.replace(self.path)

    def by_model(
        self, days: int | None = None, today: date | None = None
    ) -> dict[str, Total]:
        """Totaux par modèle sur les `days` derniers jours, ou depuis le début."""
        first = ""
        if days:
            first = ((today or date.today()) - timedelta(days=days - 1)).isoformat()
        sums: dict[str, dict[str, int]] = {}
        for day, models in self._load().items():
            if day >= first:
                for model, row in models.items():
                    total = sums.setdefault(model, dict.fromkeys(_KEYS, 0))
                    for key in _KEYS:
                        total[key] += row[key]
        found = {model: Total(**row) for model, row in sums.items()}
        return dict(sorted(found.items(), key=lambda item: -item[1].tokens))

    def total(self, days: int | None = None, today: date | None = None) -> Total:
        rows = self.by_model(days, today).values()
        return Total(*(sum(getattr(row, key) for row in rows) for key in _KEYS))


@dataclass(frozen=True)
class Footprint:
    memory: int  # octets
    cpu: float  # secondes de processeur utilisées depuis le lancement
    seconds: float  # temps écoulé depuis le lancement
    disk: int  # octets


def footprint(data_dir: Path, proc: Path = PROC) -> Footprint:
    """Ce que Michel lui-même consomme."""
    ticks = os.sysconf("SC_CLK_TCK")
    fields = stat_fields(proc / "self")
    uptime = float((proc / "uptime").read_text().split()[0])
    seconds = max(uptime - int(fields[19]) / ticks, 0.01)
    # Pss : la mémoire partagée avec d'autres programmes est comptée en proportion.
    lines = (proc / "self" / "smaps_rollup").read_text().splitlines()
    memory = next(int(line.split()[1]) for line in lines if line.startswith("Pss:"))
    disk = 0
    for path in data_dir.rglob("*"):
        try:
            disk += path.lstat().st_size if path.is_file() else 0
        except OSError:
            continue
    cpu = (int(fields[11]) + int(fields[12])) / ticks
    return Footprint(memory * 1024, cpu, seconds, disk)


def duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 1:
        return "moins d'une minute"
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 24 * 60:
        return f"{minutes // 60} h {minutes % 60:02d}"
    return time.strftime(f"{minutes // 1440} j %H h", time.gmtime(seconds % 86400))
