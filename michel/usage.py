"""Compte les tokens par jour et par modèle. Aucun texte n'est conservé."""

import json
import math
import os
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from michel.i18n import t
from michel.models import Spent
from michel.processes import PROC, stat_fields

_KEYS = ("requests", "sent", "received", "unknown", "priced", "cost")


@dataclass(frozen=True)
class Total:
    requests: int = 0
    sent: int = 0
    received: int = 0
    unknown: int = 0  # appels dont le service n'a pas donné le compte
    priced: int = 0  # appels dont le coût est connu
    cost: float = 0  # dollars

    @property
    def tokens(self) -> int:
        return self.sent + self.received


def _count(value) -> int:
    valid = isinstance(value, int) and not isinstance(value, bool) and value >= 0
    return value if valid else 0


def _money(value) -> float | None:
    valid = isinstance(value, int | float) and not isinstance(value, bool)
    return float(value) if valid and 0 <= value < 1e9 else None


def spent(
    model: str, usage: object, price: tuple[float, float] | None, seconds: float = 0
) -> Spent:
    """Lit le champ `usage` d'une réponse du service."""
    fields = usage if isinstance(usage, dict) else {}
    sent = _count(fields.get("prompt_tokens"))
    received = _count(fields.get("completion_tokens"))
    cost = _money(fields.get("cost"))  # quelques services le donnent eux-mêmes
    if cost is None and price and sent + received:
        cost = (sent * price[0] + received * price[1]) / 1e6
    return Spent(model, sent, received, cost, seconds)


def _clean_row(row: dict) -> dict:
    clean: dict = {key: _count(row.get(key)) for key in _KEYS}
    clean["cost"] = _money(row.get("cost")) or 0.0
    return clean


def ticks(maximum: float, whole: bool = True) -> list[float]:
    """Graduations rondes de 0 jusqu'au premier palier qui couvre `maximum`."""
    if maximum <= 0:
        return [0, 1]
    power = 10 ** math.floor(math.log10(maximum / 3))
    step = next(n * power for n in (1, 2, 5, 10, 20) if n * power * 3 >= maximum)
    if whole:
        step = max(1, round(step))
    count = math.ceil(maximum / step - 1e-9)
    return [round(step * n, 10) for n in range(count + 1)]


class Usage:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def _load(self) -> dict[str, dict[str, dict]]:
        """{jour: {modèle: compteurs}}, en ignorant ce qui est illisible."""
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        days = {}
        for day, models in data.items() if isinstance(data, dict) else ():
            if isinstance(models, dict):
                days[day] = {
                    model: _clean_row(row)
                    for model, row in models.items()
                    if isinstance(row, dict)
                }
        return days

    def record(
        self,
        model: str,
        usage: object,
        price: tuple[float, float] | None = None,
        today: date | None = None,
    ) -> None:
        """`usage` est le champ du même nom dans la réponse du service.

        Le coût est figé à l'appel : changer de prix ne réécrit pas le passé.
        """
        call = spent(model, usage, price)
        added = (
            1,
            call.sent,
            call.received,
            int(not call.sent + call.received),
            int(call.cost is not None),
            call.cost or 0.0,
        )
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
        sums: dict[str, dict] = {}
        for day, models in self._load().items():
            if day >= first:
                for model, row in models.items():
                    total = sums.setdefault(model, dict.fromkeys(_KEYS, 0))
                    for key in _KEYS:
                        total[key] += row[key]
        found = {model: Total(**row) for model, row in sums.items()}
        return dict(sorted(found.items(), key=lambda item: -item[1].tokens))

    def total(self, days: int | None = None, today: date | None = None) -> Total:
        return _sum(self.by_model(days, today).values())

    def by_day(self, days: int, today: date | None = None) -> list[tuple[date, Total]]:
        """Un total par jour, jours vides compris, du plus ancien à aujourd'hui."""
        saved, last = self._load(), today or date.today()
        found = []
        for back in range(days - 1, -1, -1):
            day = last - timedelta(days=back)
            rows = saved.get(day.isoformat(), {}).values()
            found.append((day, _sum(Total(**row) for row in rows)))
        return found


def _sum(totals: Iterable[Total]) -> Total:
    rows = list(totals)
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
        return t("moins d'une minute")
    if minutes < 60:
        return t("{n} min", n=minutes)
    if minutes < 24 * 60:
        return t("{h} h {m}", h=minutes // 60, m=f"{minutes % 60:02d}")
    days, hours = minutes // 1440, minutes % 1440 // 60
    return t("{d} j {h} h", d=days, h=f"{hours:02d}")
