"""Barre d'assistance : elle répond, mais n'agit jamais elle-même.

Toute action passe par la fenêtre principale, donc par la demande d'accord.
"""

import threading
from datetime import datetime

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango  # noqa: E402

from michel import settings  # noqa: E402
from michel.actions import actions_for  # noqa: E402
from michel.i18n import N, t  # noqa: E402
from michel.intent import understand  # noqa: E402
from michel.llm import Brain, Reply  # noqa: E402
from michel.models import Event  # noqa: E402
from michel.render import clean  # noqa: E402

CSS = """
window.michel-bar { border-radius: 22px; }
.michel-bar entry {
  font-size: 1.25em; background: none; box-shadow: none; outline: none; border: none;
}
.orb {
  min-width: 26px; min-height: 26px; border-radius: 99px;
  background-image: linear-gradient(135deg, #62a0ea, #9141ac);
  transition: background-image 300ms;
}
.orb.success { background-image: linear-gradient(135deg, #57e389, #26a269); }
.orb.warning { background-image: linear-gradient(135deg, #f9f06b, #e5a50a); }
.orb.error { background-image: linear-gradient(135deg, #ff7b63, #c01c28); }
.orb.thinking { animation: breathe 900ms ease-in-out infinite alternate; }
@keyframes breathe { from { opacity: 1; } to { opacity: 0.35; } }
"""
_STATES = {
    "probablement légitime": ("success", N("Je ne vois rien de suspect.")),
    "douteux": ("warning", N("J'ai un doute.")),
    "dangereux": ("error", N("Attention, je te le déconseille.")),
}
_HELP = N(
    "Colle une commande ou le chemin d'un fichier, et je te dis ce que j'en pense. "
    "Tu peux aussi écrire « presse-papier », « processus », "
    "« consommation », « historique » ou « réglages »."
)

AI_NEEDS = N(
    "Il me faut l'adresse du service et ta clé API. Sans IA, je vérifie quand même les "
    "commandes et les fichiers, avec mes règles locales."
)


def greeting(hour: int) -> str:
    return t("Bonsoir") if hour >= 18 or hour < 5 else t("Bonjour")


class Bar(Gtk.ApplicationWindow):  # Adw impose 200 px de haut
    def __init__(
        self,
        application: Adw.Application,
        open_window,
        open_settings,
        open_processes,
        consult,
        brain: Brain,
    ):
        """`open_window(event, action)` montre un événement, voire demande l'accord."""
        super().__init__(
            application=application,
            title="Michel",
            default_width=620,
            resizable=False,
            hide_on_close=True,
        )
        self.add_css_class("michel-bar")
        # Un titre invisible garde les coins arrondis et l'ombre, sans barre de titre.
        self.set_titlebar(Gtk.Box(visible=False))
        self._open_window = open_window
        self._open_settings = open_settings
        self._open_processes = open_processes
        self._consult = consult
        self._brain = brain
        self._request = 0
        self._inviting = False  # la réponse affichée propose de régler l'IA

        self.orb = Gtk.Box(valign=Gtk.Align.CENTER, css_classes=["orb"])
        self.entry = Gtk.Entry(hexpand=True)
        self.entry.connect("activate", self._on_activate)
        line = Gtk.Box(spacing=10)
        line.append(self.orb)
        line.append(self.entry)
        self.checks_button = self._icon_button(
            "security-high-symbolic", t("Vérifier"), self._leave
        )
        self.processes_button = self._icon_button(
            "view-list-symbolic", t("Processus"), self._show_processes
        )
        self.settings_button = self._icon_button(
            "emblem-system-symbolic", t("Réglages"), self._show_settings
        )
        self.close_button = self._icon_button(
            "window-close-symbolic",
            t("Fermer la barre (Échap). Michel reste en arrière-plan."),
            lambda: self.set_visible(False),
        )
        line.append(self.checks_button)
        line.append(self.processes_button)
        line.append(self.settings_button)
        line.append(self.close_button)

        self.title_label = self._label("heading")
        self.text_label = self._label("dim-label")
        self.buttons = Gtk.Box(spacing=8, margin_top=6)
        answer = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
            margin_top=10,
            margin_start=36,
        )
        for child in (self.title_label, self.text_label, self.buttons):
            answer.append(child)
        self.revealer = Gtk.Revealer(
            child=answer, transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN
        )

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            margin_top=16,
            margin_bottom=16,
            margin_start=18,
            margin_end=18,
        )
        box.append(line)
        box.append(self.revealer)
        self.set_child(Gtk.WindowHandle(child=box))

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self.connect("notify::is-active", self._on_focus)

    @staticmethod
    def _icon_button(icon: str, tip: str, callback) -> Gtk.Button:
        button = Gtk.Button(
            icon_name=icon,
            tooltip_text=tip,
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "circular"],
        )
        button.connect("clicked", lambda _button: callback())
        return button

    def _show_processes(self) -> None:
        self.set_visible(False)
        self._open_processes()

    def _show_settings(self, page: str = "") -> None:
        self.set_visible(False)
        self._open_settings(page, True)

    @staticmethod
    def _label(css: str) -> Gtk.Label:
        label = Gtk.Label(xalign=0, wrap=True, max_width_chars=60, css_classes=[css])
        label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        return label

    def toggle(self) -> None:
        if self.get_visible():
            self.set_visible(False)
            return
        self._request += 1
        self.entry.set_text("")
        hello = greeting(datetime.now().hour)
        self.entry.set_placeholder_text(
            t("{hello}, je vérifie quoi pour toi ?", hello=hello)
        )
        self._state("")
        self._inviting = False
        self.revealer.set_reveal_child(False)
        if not self._brain.configured and not settings.load().ai_declined:
            self._invite(t("Veux-tu me brancher une IA ?"), decline=True)
        self.back()

    def _invite(self, title: str, decline: bool = False) -> None:
        buttons = [(t("Configurer l'IA"), lambda: self._show_settings("ai"))]
        if decline:
            buttons.append((t("Sans IA"), self._decline))
        self.say(title, t(AI_NEEDS), buttons=buttons)
        self._inviting = True

    def _decline(self) -> None:
        current = settings.load()
        current.ai_declined = True
        try:
            settings.save(current)
        except OSError as error:
            self._failed(str(error))
            return
        self.say(t("D'accord, sans IA."), t(_HELP))

    def back(self) -> None:
        """Rouvre la barre telle qu'on l'a laissée, avec sa dernière réponse."""
        if not self.entry.get_placeholder_text():
            self.toggle()  # jamais ouverte : rien à retrouver
            return
        if self._inviting and self._brain.configured:
            self._inviting = False
            self.revealer.set_reveal_child(False)
        self.present()
        self.entry.grab_focus()

    def _on_key(self, _controller, key, _code, _state) -> bool:
        if key == Gdk.KEY_Escape:
            self.set_visible(False)
            return True
        return False

    def _on_focus(self, *_args) -> None:
        if not self.is_active() and self.get_visible():
            self.set_visible(False)

    def _state(self, name: str) -> None:
        self.orb.set_css_classes(["orb", name] if name else ["orb"])

    # Conversation

    def _on_activate(self, _entry) -> None:
        text = self.entry.get_text()
        if not text.strip():
            return
        self._request += 1
        intent, content = understand(text)
        if intent == "window":
            self._leave()
        elif intent == "settings":
            self._show_settings()
        elif intent == "usage":
            self._show_settings("usage")
        elif intent == "processes":
            self._show_processes()
        elif intent == "hello":
            self.say(t("{hello} !", hello=greeting(datetime.now().hour)), t(_HELP))
        elif intent == "help":
            self.say(t("Voici ce que je sais faire."), t(_HELP))
        elif intent == "clipboard":
            self._read_clipboard()
        elif intent == "file":
            self._think(lambda: self._brain.file(content))
        elif intent == "command":
            self._think(lambda: self._brain.command(content))
        elif self._brain.enabled:
            self._think(lambda: self._brain.chat(text), self._chatted)
        elif not self._brain.configured:
            self._invite(t("Il me faut une IA pour répondre à ça."))
        else:
            self.say(t("Je n'ai pas compris."), t(_HELP))

    def _read_clipboard(self) -> None:
        def done(clipboard, result):
            try:
                text = clipboard.read_text_finish(result)
            except GLib.Error:
                text = None
            if text:
                self._think(lambda: self._brain.clipboard(text))
            else:
                self.say(t("Ton presse-papier ne contient pas de texte."))

        self.get_clipboard().read_text_async(None, done)

    def _think(self, work, done=None) -> None:
        self._state("thinking")
        request = self._request

        def finish(callback, value):
            if request == self._request:  # sinon, une autre question a suivi
                callback(value)

        def target():
            try:
                value = work()
            except Exception as error:  # affiché à l'utilisateur
                GLib.idle_add(finish, self._failed, str(error))
            else:
                GLib.idle_add(finish, done or self.answer, value)

        threading.Thread(target=target, daemon=True).start()

    def _failed(self, error: str) -> None:
        self.say(t("Je n'y arrive pas."), error)

    def _chatted(self, reply: Reply) -> None:
        if not reply.command:
            text = reply.text[:1200] or t("Le service n'a rien répondu.")
            self.say(t("Voici ma réponse."), text)
            return

        def decide():
            self.set_visible(False)
            self.say(t("La suite est dans la fenêtre."))
            self._consult(reply)

        why = reply.text or t("Son résultat m'aidera à te répondre.")
        self.say(
            t("Veux-tu exécuter une commande ?"),
            f"{why}\n{reply.command}",
            buttons=[
                (t("Voir et décider…"), decide),
                (t("Non"), lambda: self.say(t("D'accord, je ne lance rien."))),
            ],
        )

    def answer(self, event: Event) -> None:
        state, sentence = _STATES[event.level]
        reasons = event.opinion or " · ".join(t(r) for r in event.reasons[:2])
        buttons = [(t("Détails"), lambda: self._leave(event))]
        for action in actions_for(event):
            buttons.append((f"{action.label}…", lambda a=action: self._leave(event, a)))
        trust = t("Confiance {n}/100", n=event.trust)
        self.say(f"{t(sentence)} {trust}", reasons, state, buttons)

    def say(self, title: str, text: str = "", state: str = "", buttons=()) -> None:
        self._inviting = False
        self._state(state)
        self.title_label.set_label(clean(title))
        text = clean(text)
        self.text_label.set_label(text[:1].upper() + text[1:])
        self.text_label.set_visible(bool(text))
        while child := self.buttons.get_first_child():
            self.buttons.remove(child)
        for label, callback in buttons:
            button = Gtk.Button(label=label, css_classes=["pill"])
            button.connect("clicked", lambda _button, run=callback: run())
            self.buttons.append(button)
        self.buttons.set_visible(bool(buttons))
        self.revealer.set_reveal_child(True)

    def _leave(self, event: Event | None = None, action=None) -> None:
        self.set_visible(False)
        self._open_window(event, action)
