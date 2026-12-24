"""Icône de Michel dans la barre : la pastille, une icône fournie, ou une image."""

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

from michel import launcher  # noqa: E402
from michel.i18n import N, t  # noqa: E402

FOLDER = Path(__file__).parent / "icons"
OWN = "own"
ICONS = {
    "": N("Pastille (par défaut)"),
    "shield": N("Bouclier"),
    "robot": N("Robot"),
    "cat": N("Chat"),
    "owl": N("Hibou"),
    OWN: N("Mon image"),
}
_FORMATS = {"png", "jpeg", "svg"}
_MAX_BYTES = 5_000_000
_MAX_SIDE = 6000  # une petite image compressée peut en cacher une énorme
_SIZE = 96  # la barre l'affiche en 26 pixels, ou le double en HiDPI
_KEPT = 256  # pixels gardés d'une image : le dock l'affiche en grand


class Refused(Exception):
    """L'image choisie ne convient pas."""


def own_path(data_dir: Path) -> Path:
    return data_dir / "icon.png"


def adopt(source: Path, data_dir: Path) -> None:
    """Garde une copie réduite de l'image : l'original peut ensuite disparaître."""
    try:
        if not source.is_file():
            raise Refused(t("ce n'est pas un fichier"))
        if source.stat().st_size > _MAX_BYTES:
            raise Refused(t("elle dépasse {n} Mo", n=_MAX_BYTES // 1_000_000))
        kind, width, height = GdkPixbuf.Pixbuf.get_file_info(str(source))
        if not kind or kind.get_name() not in _FORMATS:
            raise Refused(t("il faut une image PNG, JPEG ou SVG"))
        if kind.get_name() != "svg" and max(width, height) > _MAX_SIDE:
            raise Refused(t("elle dépasse {n} pixels de côté", n=_MAX_SIDE))
        image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source), 512, 512, True)
        image = image.apply_embedded_orientation() or image
        # Le carré du centre : l'icône est ronde.
        side = min(image.get_width(), image.get_height())
        left, top = (image.get_width() - side) // 2, (image.get_height() - side) // 2
        square = image.new_subpixbuf(left, top, side, side)
        small = square.scale_simple(_KEPT, _KEPT, GdkPixbuf.InterpType.BILINEAR)
        data_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        temporary = own_path(data_dir).with_suffix(".tmp")
        small.savev(str(temporary), "png", [], [])
        temporary.chmod(0o600)
        temporary.replace(own_path(data_dir))
    except (OSError, GLib.Error) as error:
        raise Refused(t("je n'arrive pas à la lire")) from error


def picture(name: str, data_dir: Path) -> Gdk.Paintable | None:
    """Rien pour la pastille, ou si l'image manque ou est abîmée."""
    if name not in ICONS or not name:
        return None
    path = own_path(data_dir) if name == OWN else FOLDER / f"{name}.svg"
    try:
        image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), _SIZE, _SIZE, True)
    except GLib.Error:
        return None
    return Gdk.Texture.new_for_pixbuf(image)


def file(name: str, data_dir: Path) -> Path:
    """Fichier à donner au lanceur, qui ne sait pas dessiner la pastille."""
    if picture(name, data_dir) is None:
        return launcher.DEFAULT_ICON
    return own_path(data_dir) if name == OWN else FOLDER / f"{name}.svg"


def fill(orb: Gtk.Box, name: str, data_dir: Path) -> None:
    """Pose l'icône sur la pastille, dont la couleur reste visible tout autour."""
    while child := orb.get_first_child():
        orb.remove(child)
    if image := picture(name, data_dir):
        portrait = Gtk.Image(
            paintable=image,
            pixel_size=26,
            overflow=Gtk.Overflow.HIDDEN,
            css_classes=["portrait"],
        )
        for side in ("top", "bottom", "start", "end"):
            portrait.set_property(f"margin-{side}", 3)
        orb.append(portrait)
