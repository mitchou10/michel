"""Le haut-parleur sous chaque réponse : l'écouter, ou faire taire Michel."""

from collections.abc import Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from michel.i18n import t  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.speech import Speech  # noqa: E402


class Aloud:
    def __init__(
        self,
        speech: Speech,
        busy: Callable[[], str],
        ask: Callable[[Callable[[], None]], None],
        tell: Callable[[str], None],
    ):
        self._speech = speech
        self._busy = busy  # ce qui empêche de parler maintenant, ou « »
        self._ask = ask  # demande l'accord pour ce service, puis lit
        self._tell = tell
        self._buttons: list[Gtk.Button] = []  # ceux des messages encore affichés
        self._playing: Gtk.Button | None = None
        self._turn = 0

    @property
    def offered(self) -> bool:
        return system().speaks and self._speech.enabled

    def button(self, words: Callable[[], str]) -> Gtk.Button:
        """`words` : le texte à lire, demandé seulement au moment du clic."""
        button = Gtk.Button(css_classes=["flat", "more"], visible=False)
        button.connect("clicked", lambda _button: self._press(button, words))
        self._draw(button)
        return button

    def show(self, button: Gtk.Button) -> None:
        """Ce message est complet : il peut être lu."""
        self._buttons = [old for old in self._buttons if old.get_root()]
        self._buttons.append(button)
        button.set_visible(self.offered)

    def refresh(self) -> None:
        """Suit les réglages."""
        for button in self._buttons:
            button.set_visible(self.offered)

    def _draw(self, button: Gtk.Button) -> None:
        playing = button is self._playing
        name = "media-playback-stop" if playing else "audio-volume-high"
        button.set_icon_name(f"{name}-symbolic")
        tip = t("Arrêter la lecture") if playing else t("Écouter")
        button.set_tooltip_text(tip)
        button.update_property([Gtk.AccessibleProperty.LABEL], [tip])

    def _press(self, button: Gtk.Button, words: Callable[[], str]) -> None:
        if button is self._playing:
            self.stop()
            return
        if reason := self._busy():
            self._tell(reason)
        elif self._speech.online and not self._speech.address:
            self._tell(t("Choisis d'abord le service dans les réglages."))
        elif not self._speech.agreed:
            self._ask(lambda: self._start(button, words))
        else:
            self._start(button, words)

    def automatic(self, button: Gtk.Button) -> None:
        """Une réponse vient d'arriver : la lit, si l'utilisateur l'a demandé."""
        if not self.offered or not self._speech.automatic or self._busy():
            return
        window = button.get_root()
        if not window or not window.get_visible():
            return  # la barre a été fermée entre-temps
        if self._speech.agreed:
            button.emit("clicked")
        else:
            self._tell(t("Clique sur le haut-parleur pour choisir si je peux lire."))

    def _start(self, button: Gtk.Button, words: Callable[[], str]) -> None:
        self.stop()
        self._playing = button
        self._draw(button)
        self._tell("")
        turn = self._turn
        self._speech.read(
            words(), lambda problem: GLib.idle_add(self._over, turn, problem)
        )

    def _over(self, turn: int, problem: str) -> None:
        if turn != self._turn:
            return
        self.stop()
        if problem:
            self._tell(t("Je ne peux pas lire à voix haute : {why}.", why=problem))

    def stop(self) -> bool:
        """Se tait. Renvoie False s'il n'y avait rien à arrêter."""
        self._turn += 1
        button, self._playing = self._playing, None
        if not button:
            return False
        self._speech.stop()
        self._draw(button)
        return True
