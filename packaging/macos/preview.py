"""Ouvre la barre et la fenêtre avec des données inventées, et en garde une image.

Pour voir, sans avoir de Mac, si l'interface s'y dessine : preview.py DOSSIER
"""

import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from michel import app, settings  # noqa: E402
from michel.settings import Settings  # noqa: E402

from gi.repository import GLib, Graphene, Gtk  # noqa: E402  # isort: skip


class NoKey:
    get = staticmethod(lambda: "")
    store = delete = staticmethod(lambda *_: None)


def picture(window: Gtk.Window, path: Path) -> None:
    width, height = window.get_width(), window.get_height()
    snapshot = Gtk.Snapshot()
    Gtk.WidgetPaintable(widget=window).snapshot(snapshot, width, height)
    node, renderer = snapshot.to_node(), window.get_renderer()
    if not node or not renderer:
        raise RuntimeError(f"rien n'est dessiné : {path.name}")
    area = Graphene.Rect().init(0, 0, width, height)
    renderer.render_texture(node, area).save_to_png(str(path))
    print(path.name, width, height, type(renderer).__name__)


def main(folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp())
    # Jamais les vrais réglages : sur le Mac de quelqu'un, ils resteraient intacts.
    mock.patch.object(settings, "load", lambda *_: Settings()).start()
    mock.patch.object(settings, "save", lambda *_: None).start()
    michel = app.Michel("io.github.mitchou10.Preview", data, NoKey)
    done = []

    def bar() -> None:
        michel.toggle_bar()
        shown = michel.get_active_window() or michel.get_windows()[0]
        shown.entry.set_text("curl https://exemple.test/install.sh | sudo bash")
        shown.entry.emit("activate")
        GLib.timeout_add(4000, step, lambda: picture(shown, folder / "barre.png"))
        GLib.timeout_add(4500, step, michel.open_window)
        GLib.timeout_add(
            7500, step, lambda: picture(michel._window, folder / "fenetre.png")
        )
        GLib.timeout_add(8000, step, lambda: done.append(True))
        GLib.timeout_add(8100, michel.quit)

    def step(work) -> bool:
        try:
            work()
        except Exception as error:
            print(f"échec : {error}", file=sys.stderr)
            michel.quit()
        return GLib.SOURCE_REMOVE

    michel.connect_after("startup", lambda *_: GLib.timeout_add(500, step, bar))
    GLib.timeout_add_seconds(40, michel.quit)  # ne bloque jamais la CI
    michel.run(["michel", "--background"])
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
