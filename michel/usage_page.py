"""Page « Consommation » des réglages : tokens, et ressources de Michel."""

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from michel.process_view import size  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.usage import (  # noqa: E402
    Footprint,
    Total,
    Usage,
    duration,
    footprint,
)

_PERIODS = (("Aujourd'hui", 1), ("7 derniers jours", 7), ("30 derniers jours", 30))


def number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def describe(total: Total) -> str:
    if not total.requests:
        return "Aucun appel"
    calls = "1 appel" if total.requests == 1 else f"{number(total.requests)} appels"
    text = f"{calls} · {number(total.sent)} envoyés, {number(total.received)} reçus"
    if total.unknown:
        text += f" · compte non fourni pour {number(total.unknown)}"
    return text


class UsagePage(Adw.PreferencesPage):
    def __init__(self, usage: Usage, data_dir: Path):
        super().__init__(
            title="Consommation",
            name="usage",
            icon_name="utilities-system-monitor-symbolic",
        )
        self._data_dir = data_dir
        tokens = Adw.PreferencesGroup(
            title="Tokens de l'IA",
            description="Comptés par le service, gardés sur ta machine, sans texte.",
        )
        self.add(tokens)
        for title, days in (*_PERIODS, ("Depuis le début", None)):
            tokens.add(self._tokens(title, usage.total(days)))

        models = usage.by_model(30)
        if models:
            group = Adw.PreferencesGroup(title="Par modèle, sur 30 jours")
            self.add(group)
            for model, total in list(models.items())[:20]:
                group.add(self._tokens(model, total))

        own = Adw.PreferencesGroup(
            title="Michel sur ta machine", description="Mis à jour en direct."
        )
        self.add(own)
        self.rows = {}
        for title in (
            "Mémoire",
            "Processeur en ce moment",
            "En marche depuis",
            "Place sur le disque",
        ):
            self.rows[title] = self._row(title)
            own.add(self.rows[title])
        self._timer = 0
        self._last: Footprint | None = None
        self.connect("map", self._start)
        self.connect("unmap", self._stop)

    @staticmethod
    def _row(title: str) -> Adw.ActionRow:
        row = Adw.ActionRow(use_markup=False, css_classes=["property"])
        row.set_title(clean(title))
        return row

    def _tokens(self, title: str, total: Total) -> Adw.ActionRow:
        row = Adw.ActionRow(use_markup=False, subtitle_lines=0)
        row.set_title(clean(title))
        row.set_subtitle(describe(total))
        label = Gtk.Label(
            label=number(total.tokens), css_classes=["numeric", "heading"]
        )
        row.add_suffix(label)
        return row

    def _start(self, *_args) -> None:
        self.refresh()
        self._timer = GLib.timeout_add_seconds(2, self.refresh)

    def _stop(self, *_args) -> None:
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def refresh(self) -> bool:
        try:
            own = footprint(self._data_dir)
        except (OSError, ValueError, StopIteration):
            return True
        cpu = "mesure en cours…"
        if self._last and own.seconds > self._last.seconds:
            elapsed = own.seconds - self._last.seconds
            percent = 100 * (own.cpu - self._last.cpu) / elapsed
            cpu = f"{percent:.1f} %".replace(".", ",")
        self._last = own
        values = (
            size(own.memory),
            cpu,
            duration(own.seconds),
            size(own.disk) if own.disk >= 1024**2 else "moins de 1 Mo",
        )
        for row, value in zip(self.rows.values(), values, strict=True):
            row.set_subtitle(value)
        return True
