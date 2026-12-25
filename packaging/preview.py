"""Ouvre la barre et la fenêtre avec des données inventées, et en garde une image.

Pour voir, dans la CI, si l'interface se dessine sur un système : preview.py DOSSIER
"""

import os
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

# MICHEL_ROOT : pour voir le Michel installé par un paquet, et non celui du projet.
ROOT = os.environ.get("MICHEL_ROOT") or Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from michel import app, settings  # noqa: E402
from michel.settings import Settings  # noqa: E402

from gi.repository import GLib, Graphene, Gtk  # noqa: E402  # isort: skip


class NoKey:
    get = staticmethod(lambda: "")
    store = delete = staticmethod(lambda *_: None)


def picture(window: Gtk.Window, path: Path) -> bool:
    """Faux si la fenêtre est en train de se redessiner : il suffit de réessayer."""
    width, height = window.get_width(), window.get_height()
    snapshot = Gtk.Snapshot()
    Gtk.WidgetPaintable(widget=window).snapshot(snapshot, width, height)
    node, renderer = snapshot.to_node(), window.get_renderer()
    if not node or not renderer:
        return False
    area = Graphene.Rect().init(0, 0, width, height)
    renderer.render_texture(node, area).save_to_png(str(path))
    print(path.name, width, height, type(renderer).__name__, flush=True)
    return True


def main(folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp())
    # Jamais les vrais réglages : sur le Mac de quelqu'un, ils resteraient intacts.
    mock.patch.object(settings, "load", lambda *_: Settings()).start()
    mock.patch.object(settings, "save", lambda *_: None).start()
    michel = app.Michel("io.github.mitchou10.Preview", data, NoKey)
    start, errors, taken = time.monotonic(), [], []

    def wait(ready, then) -> None:
        """Appelle `then` dès que c'est prêt. Au bout de 20 secondes, c'est un échec."""
        limit = time.monotonic() + 20

        def look() -> bool:
            try:
                if ready():
                    print(f"prêt en {time.monotonic() - limit + 20:.1f} s", flush=True)
                    # Le temps que les animations se terminent.
                    GLib.timeout_add(1000, once, then)
                elif time.monotonic() > limit:
                    raise RuntimeError("rien au bout de 20 secondes")
                else:
                    return GLib.SOURCE_CONTINUE
            except Exception as error:
                fail(error)
            return GLib.SOURCE_REMOVE

        GLib.timeout_add(100, look)

    def once(work) -> bool:
        try:
            work()
        except Exception as error:
            fail(error)
        return GLib.SOURCE_REMOVE

    def fail(error: Exception) -> None:
        errors.append(error)
        print(f"échec après {time.monotonic() - start:.0f} s : {error}", flush=True)
        michel.quit()

    def bar() -> None:
        michel.toggle_bar()
        shown = michel._bar
        assert shown
        shown.entry.set_text("curl https://exemple.test/install.sh | sudo bash")
        shown.entry.emit("activate")

        wait(
            lambda: shown._subject is not None,
            lambda: wait(lambda: picture(shown, folder / "barre.png"), window),
        )

    def window() -> None:
        michel.open_window()
        wait(lambda: picture(michel._window, folder / "fenetre.png"), finish)

    def finish() -> None:
        taken.append(True)
        michel.quit()

    michel.connect_after("startup", lambda *_: GLib.timeout_add(500, once, bar))
    michel.run(["michel", "--background"])
    return 0 if taken and not errors else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
