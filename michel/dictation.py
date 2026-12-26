"""Le micro de la barre : la voix devient un texte à relire, jamais envoyé tout seul.

Une voix ne donne jamais un accord : le micro se coupe dès que Michel en attend un.
"""

import threading
import time
from collections.abc import Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

from michel.i18n import t  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.voice import Voice, heard, wav  # noqa: E402

MAX_SECONDS = 60


class Dictation:
    """Le bouton du micro, la ligne qui dit ce qu'il fait, et l'écoute."""

    def __init__(
        self,
        voice: Voice,
        entry: Gtk.Entry,
        busy: Callable[[], str],
        ask: Callable[[], None],
        hush: Callable[[], object],
    ):
        self._voice = voice
        self._entry = entry
        self._busy = busy  # ce qui empêche d'écouter maintenant, ou « »
        self._ask = ask  # demande l'accord pour ce service
        self._hush = hush  # fait taire Michel : le micro l'entendrait
        self._mic = None  # micro ouvert
        self._turn = 0  # une réponse arrivée après une annulation est ignorée
        self._start = 0.0
        self.waiting = False  # le service transforme la voix en texte
        self.spoken = False  # le champ contient un texte dicté
        self.button = Gtk.Button(
            valign=Gtk.Align.CENTER, css_classes=["flat", "circular", "microphone"]
        )
        self.button.connect("clicked", lambda _button: self.press())
        self.status = Gtk.Label(
            xalign=0,
            wrap=True,
            max_width_chars=60,
            margin_top=8,
            margin_start=36,
            visible=False,
        )
        entry.connect("changed", self._typed)
        self.refresh()

    @property
    def listening(self) -> bool:
        return self._mic is not None

    def refresh(self) -> None:
        """Suit les réglages : pas de bouton sans service choisi."""
        self.button.set_visible(system().hears and self._voice.enabled)
        if not self.button.get_visible():
            self.cancel()
        self._draw()

    def _draw(self) -> None:
        name = "media-playback-stop" if self.listening else "audio-input-microphone"
        self.button.set_icon_name(f"{name}-symbolic")
        self.button.set_sensitive(not self.waiting)
        tip = t("Finir de dicter") if self.listening else t("Dicter")
        self.button.set_tooltip_text(tip)
        self.button.update_property([Gtk.AccessibleProperty.LABEL], [tip])
        if self.listening:
            self.button.add_css_class("listening")
        else:
            self.button.remove_css_class("listening")

    def tell(self, text: str) -> None:
        self.status.set_label(clean(text))
        self.status.set_visible(bool(text))

    def press(self) -> None:
        """Un clic ouvre le micro, le suivant le ferme."""
        if self.listening:
            self.finish()
        elif self.waiting:
            return
        elif reason := self._busy():
            self.tell(reason)
        elif not self._voice.address:
            self.tell(t("Choisis d'abord le service dans les réglages."))
        elif not self._voice.agreed:
            self.tell("")
            self._ask()
        else:
            self.listen()

    def listen(self) -> None:
        """À n'appeler qu'en réponse à un clic, une fois l'accord donné."""
        self.cancel()
        self._hush()
        try:
            self._mic = system().microphone()(self._broken)
        except OSError as error:
            self._broken(str(error))
            return
        self._start = time.monotonic()
        self._draw()
        self._tick(self._turn)
        GLib.timeout_add(250, self._tick, self._turn)

    def _tick(self, turn: int) -> bool:
        if turn != self._turn or not self.listening:
            return GLib.SOURCE_REMOVE
        seconds = int(time.monotonic() - self._start)
        if seconds >= MAX_SECONDS:
            self.finish()
            return GLib.SOURCE_REMOVE
        self.tell(
            t(
                "Micro ouvert, {n} s. Clique pour finir, Échap pour annuler.",
                n=seconds,
            )
        )
        return GLib.SOURCE_CONTINUE

    def _broken(self, reason: str) -> None:
        self.cancel()
        self.tell(t("Je ne peux pas t'écouter : {reason}.", reason=reason))

    def _close(self) -> bytes:
        mic, self._mic = self._mic, None
        return mic.close() if mic else b""

    def finish(self) -> None:
        """Coupe le micro et fait transformer la voix en texte."""
        sound = self._close()
        self._entry.grab_focus_without_selecting()
        if not heard(sound):
            self._draw()
            self.tell(t("Je n'ai rien entendu. Ton micro est peut-être coupé."))
            return
        self.waiting = True
        self._draw()
        self.tell(t("Je transforme ta voix en texte… Échap pour annuler."))
        turn = self._turn

        def work() -> None:
            try:
                text, problem = self._voice.transcribe(wav(sound)), ""
            except Exception as error:  # affiché à l'utilisateur
                text, problem = "", str(error)
            GLib.idle_add(self._received, turn, text, problem)

        threading.Thread(target=work, daemon=True).start()

    def _received(self, turn: int, text: str, problem: str) -> None:
        if turn != self._turn:
            return
        self.waiting = False
        self._draw()
        if problem:
            self._broken(problem)
        elif not text:
            self.tell(t("Le service n'a reconnu aucun mot."))
        else:
            self.tell("")
            self._write(text)

    def _write(self, text: str) -> None:
        """Ajoute le texte là où était le curseur, sans rien envoyer."""
        old, place = self._entry.get_text(), self._entry.get_position()
        before, after = old[:place], old[place:]
        if before and not before[-1].isspace():
            text = f" {text}"
        if after and not after[0].isspace():
            text = f"{text} "
        self._entry.set_text(before + text + after)
        self._entry.set_position(len(before + text))
        self.spoken = True

    def _typed(self, _entry) -> None:
        if not self._entry.get_text():
            self.spoken = False
        if not self.listening and not self.waiting:
            self.tell("")

    def cancel(self) -> bool:
        """Coupe le micro et oublie le son. Renvoie False s'il n'y avait rien."""
        active = self.listening or self.waiting
        self._turn += 1
        self._close()
        self.waiting = False
        if active:
            self._draw()
            self.tell("")
        return active
