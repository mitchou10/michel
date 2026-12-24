"""Page « Consommation » des réglages : tokens, et ressources de Michel."""

from datetime import date
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from michel import i18n  # noqa: E402
from michel.chart import DayChart  # noqa: E402
from michel.i18n import N, number, t  # noqa: E402
from michel.platforms.base import Unsupported  # noqa: E402
from michel.process_view import size  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.usage import (  # noqa: E402
    Footprint,
    Total,
    Usage,
    duration,
    footprint,
)

DAYS = 30
_PERIODS = (
    (N("Aujourd'hui"), 1),
    (N("7 derniers jours"), 7),
    (N("30 derniers jours"), 30),
)


def short(value: float) -> str:
    """Graduation : 800, 2 000, 10 k, 1,5 M."""
    for limit, unit in ((1_000_000, "M"), (10_000, "k")):
        if value >= limit:
            scale = 1_000_000 if unit == "M" else 1000
            return f"{number(value / scale, 2, trim=True)} {unit}"
    return number(int(value))


def money(value: float) -> str:
    if 0 < value < 0.0001:
        return t("moins de 0,0001 $")
    digits = 4 if 0 < value < 0.01 else 2
    return t("{amount} $", amount=number(value, digits))


def money_tick(value: float) -> str:
    return t("{amount} $", amount=number(value, 10, trim=True))


def describe(total: Total) -> str:
    if not total.requests:
        return t("Aucun appel")
    one = total.requests == 1
    parts = [
        t("1 appel") if one else t("{n} appels", n=number(total.requests)),
        t(
            "{sent} envoyés, {received} reçus",
            sent=number(total.sent),
            received=number(total.received),
        ),
    ]
    if total.unknown:
        parts.append(t("compte non fourni pour {n}", n=number(total.unknown)))
    if not total.priced:
        parts.append(t("coût inconnu"))
    elif total.priced == total.requests:
        parts.append(t("environ {cost}", cost=money(total.cost)))
    else:
        left = number(total.requests - total.priced)
        parts.append(
            t("environ {cost}, sans compter {n} appels", cost=money(total.cost), n=left)
        )
    return " · ".join(parts)


class UsagePage(Adw.PreferencesPage):
    def __init__(self, usage: Usage, data_dir: Path):
        super().__init__(
            title=t("Consommation"),
            name="usage",
            icon_name="utilities-system-monitor-symbolic",
        )
        self._data_dir = data_dir
        days = usage.by_day(DAYS)
        if any(total.requests for _, total in days):
            self._add_charts(days)

        tokens = Adw.PreferencesGroup(
            title=t("Tokens de l'IA"),
            description=t("Comptés par le service, gardés sur ta machine, sans texte."),
        )
        self.add(tokens)
        for title, days in (*_PERIODS, (N("Depuis le début"), None)):
            tokens.add(self._tokens(t(title), usage.total(days)))

        models = usage.by_model(DAYS)
        if models:
            group = Adw.PreferencesGroup(title=t("Par modèle, sur {n} jours", n=DAYS))
            self.add(group)
            for model, total in list(models.items())[:20]:
                group.add(self._tokens(model, total))

        own = Adw.PreferencesGroup(
            title=t("Michel sur ta machine"), description=t("Mis à jour en direct.")
        )
        self.add(own)
        self.rows = []
        for title in (
            t("Mémoire"),
            t("Processeur en ce moment"),
            t("En marche depuis"),
            t("Place sur le disque"),
        ):
            self.rows.append(self._row(title))
            own.add(self.rows[-1])
        self._timer = 0
        self._last: Footprint | None = None
        self.connect("map", self._start)
        self.connect("unmap", self._stop)

    def _add_charts(self, days: list[tuple[date, Total]]) -> None:
        dates = [day for day, _ in days]
        group = Adw.PreferencesGroup(title=t("Par jour, sur {n} jours", n=DAYS))
        self.add(group)
        tokens = [float(total.tokens) for _, total in days]
        group.add(self._chart(t("Tokens"), days, dates, tokens, short, number))
        costs = [total.cost for _, total in days]
        if any(costs):
            chart = self._chart(
                t("Coût estimé"), days, dates, costs, money_tick, money, whole=False
            )
            group.add(chart)
        table = Adw.ExpanderRow(title=t("Détail par jour"))
        for day, total in reversed(days):
            if total.requests:
                table.add_row(self._tokens(i18n.day(day, year=True), total))
        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, margin_top=12)
        rows.add_css_class("boxed-list")
        rows.append(table)
        group.add(rows)

    @staticmethod
    def _chart(title, days, dates, values, tick, write, whole=True) -> Gtk.Widget:
        def summary(index: int | None) -> str:
            if index is None:
                return t("{total} en tout", total=write(sum(values)))
            day, total = days[index]
            return f"{i18n.day(day)} : {describe(total)}"

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=6,
            css_classes=["card", "chart"],
        )
        readout = Gtk.Label(
            label=summary(None), xalign=0, wrap=True, css_classes=["caption"]
        )
        readout.set_size_request(-1, 32)  # deux lignes : le graphique ne bouge pas
        box.append(Gtk.Label(label=title, xalign=0, css_classes=["heading"]))
        box.append(readout)
        name = t(
            "{title} par jour. Flèches gauche et droite pour lire chaque jour.",
            title=title,
        )
        box.append(
            DayChart(
                dates,
                values,
                tick,
                lambda index: readout.set_label(summary(index)),
                name,
                whole,
            )
        )
        return box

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
        except (OSError, ValueError, StopIteration, Unsupported):
            return True
        cpu = t("mesure en cours…")
        if self._last and own.seconds > self._last.seconds:
            elapsed = own.seconds - self._last.seconds
            percent = 100 * (own.cpu - self._last.cpu) / elapsed
            cpu = t("{n} %", n=number(percent, 1))
        self._last = own
        values = (
            size(own.memory),
            cpu,
            duration(own.seconds),
            size(own.disk) if own.disk >= 1024**2 else t("moins de 1 Mo"),
        )
        for row, value in zip(self.rows, values, strict=True):
            row.set_subtitle(value)
        return True
