"""Image à montrer à l'IA : lecture prudente, recadrage, zones cachées, aperçu."""

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Graphene, Gtk  # noqa: E402

from michel.i18n import t  # noqa: E402
from michel.vision import Picture, fit, region  # noqa: E402

SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
_MAX_BYTES = 50_000_000
_MAX_PIXELS = 60_000_000  # une petite image compressée peut en cacher une énorme
_LIGHT = 3_000_000  # octets : au-delà, le JPEG est bien plus léger
_WIDTH, _HEIGHT = 540, 260  # taille de l'aperçu


class BadImage(Exception):
    """Cette image ne peut pas être montrée."""


def _known(data: bytes) -> bool:
    webp = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return webp or data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))


def decode(data: bytes) -> GdkPixbuf.Pixbuf:
    if len(data) > _MAX_BYTES:
        raise BadImage(t("image trop grande"))
    if not _known(data):
        raise BadImage(t("il faut une image PNG, JPEG ou WebP"))
    large = False

    def sized(loader, width: int, height: int) -> None:
        nonlocal large
        if width * height > _MAX_PIXELS:
            large = True
            loader.set_size(1, 1)

    loader = GdkPixbuf.PixbufLoader()
    loader.connect("size-prepared", sized)
    try:
        try:
            loader.write(data)
        finally:
            loader.close()
    except GLib.Error as error:
        raise BadImage(t("je n'arrive pas à lire cette image")) from error
    image = loader.get_pixbuf()
    if large:
        raise BadImage(t("image trop grande"))
    if image is None:
        raise BadImage(t("je n'arrive pas à lire cette image"))
    return image.apply_embedded_orientation() or image


def load(path: Path) -> GdkPixbuf.Pixbuf:
    if not path.is_file():
        raise BadImage(t("ce n'est pas un fichier"))
    with path.open("rb") as file:
        return decode(file.read(_MAX_BYTES + 1))


def crop(image: GdkPixbuf.Pixbuf, area: tuple[int, int, int, int]) -> GdkPixbuf.Pixbuf:
    return image.new_subpixbuf(*area).copy()


def hide(image: GdkPixbuf.Pixbuf, area: tuple[int, int, int, int]) -> GdkPixbuf.Pixbuf:
    """Les pixels sont remplacés, pas seulement recouverts."""
    copy = image.copy()
    copy.new_subpixbuf(*area).fill(0x000000FF)
    return copy


def export(image: GdkPixbuf.Pixbuf) -> Picture:
    """Ce qui part : taille réduite, sans les métadonnées du fichier d'origine."""
    width, height = fit(image.get_width(), image.get_height())
    # `copy` et `scale_simple` ne gardent que les pixels.
    small = image.copy()
    if (width, height) != (image.get_width(), image.get_height()):
        small = image.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
    kind = "png"
    _, data = small.save_to_bufferv("png", [], [])
    if len(data) > _LIGHT:
        kind = "jpeg"
        _, data = small.save_to_bufferv("jpeg", ["quality"], ["90"])
    return Picture(bytes(data), width, height, kind)


def _rect(x: float, y: float, width: float, height: float) -> Graphene.Rect:
    return Graphene.Rect().init(x, y, width, height)


def _color(text: str) -> Gdk.RGBA:
    color = Gdk.RGBA()
    color.parse(text)
    return color


class Canvas(Gtk.Widget):
    """Aperçu de l'image. `on_select` : on peut y tracer un rectangle."""

    __gtype_name__ = "MichelCanvas"

    def __init__(self, image: GdkPixbuf.Pixbuf, on_select=None):
        super().__init__(hexpand=True)
        self._on_select = on_select
        self._start = self._end = (0.0, 0.0)
        self.update_property([Gtk.AccessibleProperty.LABEL], [t("Aperçu de l'image")])
        self.display(image)
        if on_select:
            self.set_cursor(Gdk.Cursor.new_from_name("crosshair"))
            drag = Gtk.GestureDrag()
            drag.connect("drag-begin", self._begin)
            drag.connect("drag-update", self._update)
            self.add_controller(drag)

    def display(self, image: GdkPixbuf.Pixbuf) -> None:
        self.image = image
        self._texture = Gdk.Texture.new_for_pixbuf(image)
        self._start = self._end = (0.0, 0.0)
        self.queue_resize()

    def _begin(self, drag, x: float, y: float) -> None:
        drag.set_state(Gtk.EventSequenceState.CLAIMED)  # sinon, la barre se déplace
        self.select((x, y), (x, y))

    def _update(self, drag, x: float, y: float) -> None:
        _, left, top = drag.get_start_point()
        self.select((left, top), (left + x, top + y))

    def select(self, start: tuple[float, float], end: tuple[float, float]) -> None:
        self._start, self._end = start, end
        self.queue_draw()
        if self._on_select:
            self._on_select()

    def _place(self) -> tuple[float, float, float, float]:
        """Où l'image est dessinée : (gauche, haut, largeur, hauteur)."""
        width, height = self.image.get_width(), self.image.get_height()
        ratio = min(self.get_width() / width, self.get_height() / height, 1)
        shown = width * ratio, height * ratio
        return (self.get_width() - shown[0]) / 2, 0, *shown

    @property
    def area(self) -> tuple[int, int, int, int] | None:
        left, top, width, height = self._place()
        start, end = ((x - left, y - top) for x, y in (self._start, self._end))
        size = self.image.get_width(), self.image.get_height()
        return region(start, end, (width, height), size)

    def do_measure(self, orientation, _for_size):
        width, height = self.image.get_width(), self.image.get_height()
        ratio = min(_WIDTH / width, _HEIGHT / height, 1)
        if orientation == Gtk.Orientation.HORIZONTAL:
            return 1, max(1, int(width * ratio)), -1, -1
        size = max(1, int(height * ratio))
        return size, size, -1, -1

    def do_snapshot(self, snapshot) -> None:
        left, top, width, height = self._place()
        snapshot.append_texture(self._texture, _rect(left, top, width, height))
        if not self._on_select or not (area := self.area):
            return
        ratio = width / self.image.get_width()
        x, y, wide, high = (value * ratio for value in area)
        x, y = x + left, y + top
        snapshot.append_color(
            _color("rgba(53, 132, 228, 0.3)"), _rect(x, y, wide, high)
        )
        edge = _color("rgb(53, 132, 228)")
        for line in (
            (x, y, wide, 2),
            (x, y + high - 2, wide, 2),
            (x, y, 2, high),
            (x + wide - 2, y, 2, high),
        ):
            snapshot.append_color(edge, _rect(*line))


class Editor(Gtk.Box):
    """Aperçu où l'on recadre et cache des zones. `image` est exactement ce qui part."""

    __gtype_name__ = "MichelEditor"

    def __init__(self, image: GdkPixbuf.Pixbuf):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._first = image
        self.canvas = Canvas(image, self._refresh)
        self.append(self.canvas)
        self.crop_button, self.hide_button, self.reset_button = (
            Gtk.Button(label=label, css_classes=["flat"])
            for label in (t("Recadrer"), t("Cacher"), t("Tout remettre"))
        )
        self.crop_button.connect("clicked", lambda _: self._apply(crop))
        self.hide_button.connect("clicked", lambda _: self._apply(hide))
        self.reset_button.connect("clicked", lambda _: self._change(self._first))
        row = Gtk.Box(spacing=8)
        for button in (self.crop_button, self.hide_button, self.reset_button):
            row.append(button)
        self.append(row)
        self._refresh()

    @property
    def image(self) -> GdkPixbuf.Pixbuf:
        return self.canvas.image

    def _apply(self, change) -> None:
        if area := self.canvas.area:
            self._change(change(self.image, area))

    def _change(self, image: GdkPixbuf.Pixbuf) -> None:
        self.canvas.display(image)
        self._refresh()

    def _refresh(self) -> None:
        for button in (self.crop_button, self.hide_button):
            button.set_sensitive(self.canvas.area is not None)
        self.reset_button.set_sensitive(self.image is not self._first)
