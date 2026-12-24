"""Graphique en colonnes, une par jour, dessiné par GTK."""

from collections.abc import Callable
from datetime import date

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Graphene, Gsk, Gtk, Pango  # noqa: E402

from michel.i18n import day  # noqa: E402
from michel.usage import ticks  # noqa: E402

_HEIGHT = 150
_LIGHT, _DARK = "#257de0", "#338ced"


def _rect(x: float, y: float, width: float, height: float) -> Graphene.Rect:
    return Graphene.Rect().init(x, y, width, height)


class DayChart(Gtk.Widget):
    """`on_day` reçoit la colonne survolée ou choisie au clavier, sinon None."""

    __gtype_name__ = "MichelDayChart"

    def __init__(
        self,
        days: list[date],
        values: list[float],
        write: Callable[[float], str],
        on_day: Callable[[int | None], None],
        name: str,
        whole: bool = True,
    ):
        super().__init__(focusable=True, hexpand=True)
        self._days = days
        self._values = values
        self._write = write
        self._on_day = on_day
        self._ticks = ticks(max(values, default=0), whole)
        self._active: int | None = None
        self.update_property([Gtk.AccessibleProperty.LABEL], [name])

        motion = Gtk.EventControllerMotion()
        motion.connect("motion", lambda _c, x, _y: self._select(self._at(x)))
        motion.connect("leave", lambda _c: self._select(None))
        self.add_controller(motion)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self.connect("notify::has-focus", self._on_focus)
        self._style = Adw.StyleManager.get_default()
        self._handler = 0
        self.connect("map", self._watch_theme)
        self.connect("unmap", self._forget_theme)

    def _watch_theme(self, *_args) -> None:
        self._handler = self._style.connect(
            "notify::dark", lambda *_: self.queue_draw()
        )

    def _forget_theme(self, *_args) -> None:
        self._style.disconnect(self._handler)

    def do_measure(self, orientation, _for_size):
        size = _HEIGHT if orientation == Gtk.Orientation.VERTICAL else 200
        return size, size, -1, -1

    # Choix d'un jour

    def _select(self, index: int | None) -> None:
        if index != self._active:
            self._active = index
            self.queue_draw()
            self._on_day(index)

    def _at(self, x: float) -> int | None:
        left, slot = self._columns()
        index = int((x - left) // slot)
        return index if 0 <= index < len(self._values) else None

    def _on_key(self, _controller, key, _code, _state) -> bool:
        step = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1}.get(key)
        if step is None:
            return False
        last = len(self._values) - 1
        now = last if self._active is None else self._active + step
        self._select(min(last, max(0, now)))
        return True

    def _on_focus(self, *_args) -> None:
        self._select(len(self._values) - 1 if self.has_focus() else None)

    # Dessin

    def _layout(self, text: str) -> Pango.Layout:
        layout = self.create_pango_layout(text)
        font = self.get_pango_context().get_font_description().copy()
        font.set_size(int(font.get_size() * 0.8))
        layout.set_font_description(font)
        return layout

    def _columns(self) -> tuple[float, float]:
        """Début des colonnes, et largeur réservée à chaque jour."""
        labels = [self._layout(self._write(t)).get_pixel_size()[0] for t in self._ticks]
        left = max(labels) + 8
        return left, max(1.0, (self.get_width() - left) / max(1, len(self._values)))

    def _text(self, snapshot, text: str, x: float, y: float, color) -> None:
        snapshot.save()
        snapshot.translate(Graphene.Point().init(x, y))
        snapshot.append_layout(self._layout(text), color)
        snapshot.restore()

    def do_snapshot(self, snapshot) -> None:
        ink = self.get_color()
        quiet, line = ink.copy(), ink.copy()
        quiet.alpha, line.alpha = ink.alpha * 0.7, ink.alpha * 0.13
        fill = Gdk.RGBA()
        fill.parse(_DARK if self._style.get_dark() else _LIGHT)
        faded = fill.copy()
        faded.alpha = 0.45

        left, slot = self._columns()
        text_height = self._layout("0").get_pixel_size()[1]
        top = text_height / 2
        bottom = self.get_height() - text_height - 6
        scale = (bottom - top) / self._ticks[-1]

        for tick in self._ticks:
            y = round(bottom - tick * scale)
            snapshot.append_color(line, _rect(left, y, self.get_width() - left, 1))
            label = self._write(tick)
            width = self._layout(label).get_pixel_size()[0]
            self._text(snapshot, label, left - 8 - width, y - text_height / 2, quiet)

        thick = min(24.0, max(1.0, slot - 2))
        for index, value in enumerate(self._values):
            x = left + index * slot + (slot - thick) / 2
            if value > 0:
                height = max(2.0, value * scale)
                corner = Graphene.Size().init(*[min(4.0, thick / 2, height)] * 2)
                flat = Graphene.Size().init(0, 0)
                shape = Gsk.RoundedRect()
                shape.init(
                    _rect(x, bottom - height, thick, height), corner, corner, flat, flat
                )
                other = self._active is not None and index != self._active
                snapshot.push_rounded_clip(shape)
                snapshot.append_color(faded if other else fill, shape.bounds)
                snapshot.pop()

        # Une date par semaine, en partant d'aujourd'hui, pour ne pas les serrer.
        every = 7 if len(self._days) > 10 else 1
        for index in range(len(self._days) - 1, -1, -every):
            label = day(self._days[index])
            width = self._layout(label).get_pixel_size()[0]
            x = left + (index + 0.5) * slot - width / 2
            x = min(self.get_width() - width, max(left, x))
            self._text(snapshot, label, x, bottom + 6, quiet)
