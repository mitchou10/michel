"""Barre d'assistance : une conversation avec Michel.

Une commande peut y être autorisée et lancée. Les autres actions passent par la fenêtre.
"""

import re
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, GObject, Gtk, Pango  # noqa: E402

from michel import (  # noqa: E402
    __version__,
    icon,
    journal,  # noqa: E402
    settings,
    slash,
)
from michel.actions import Action, actions_for  # noqa: E402
from michel.aloud import Aloud  # noqa: E402
from michel.analysis import analyse_command, analyse_picture  # noqa: E402
from michel.catalog import Model  # noqa: E402
from michel.chats import ME, MICHEL, Chat  # noqa: E402
from michel.dictation import Dictation  # noqa: E402
from michel.i18n import N, day, meta, number, t  # noqa: E402
from michel.intent import understand  # noqa: E402
from michel.llm import MAX_DEEP, Brain, Inquiry, LLMError, Reply, note  # noqa: E402
from michel.models import Event, Spent  # noqa: E402
from michel.picture import SUFFIXES, BadImage, Canvas, Editor, decode, export, load  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.speech import Speech  # noqa: E402
from michel.usage import Total  # noqa: E402
from michel.usage_page import describe, money  # noqa: E402
from michel.voice import Voice  # noqa: E402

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
.portrait { border-radius: 99px; }
.orb.success { background-image: linear-gradient(135deg, #57e389, #26a269); }
.orb.neutral { background-image: linear-gradient(135deg, #99c1f1, #1a5fb4); }
.orb.warning { background-image: linear-gradient(135deg, #f9f06b, #e5a50a); }
.orb.error { background-image: linear-gradient(135deg, #ff7b63, #c01c28); }
.orb.thinking { animation: breathe 900ms ease-in-out infinite alternate; }
.michel-bar .mine { padding: 6px 12px; border-radius: 14px; }
.michel-bar .entry { font-weight: normal; }
.exchange:not(:first-child) {
  border-top: 1px solid alpha(currentColor, 0.12); padding-top: 14px;
}
.michel-bar .more > button { min-height: 18px; min-width: 22px; padding: 0 2px; }
.badge {
  padding: 2px 10px; border-radius: 99px; font-size: 0.85em; font-weight: bold;
  background-color: alpha(currentColor, 0.15);
}
.microphone.listening { color: white; background-color: #c01c28; }
.michel-bar .command { padding: 8px 12px; }
@keyframes breathe { from { opacity: 1; } to { opacity: 0.35; } }
"""
_STATES = {
    "probablement légitime": ("success", N("Je ne vois rien de suspect.")),
    "inconnu": ("neutral", N("Rien de suspect, mais je ne sais pas d'où ça vient.")),
    "douteux": ("warning", N("J'ai un doute.")),
    "dangereux": ("error", N("Attention, je te le déconseille.")),
}
_HELP = N(
    "Colle une commande ou le chemin d'un fichier, et je te dis ce que j'en pense. "
    "Tu peux aussi écrire « presse-papier », « processus », "
    "« consommation », « historique » ou « réglages ». "
    "Tape / pour toutes les commandes."
)

AI_NEEDS = N(
    "Choisis un fournisseur, en ligne ou sur ta machine. Sans IA, je vérifie quand "
    "même les commandes et les fichiers, avec mes règles locales."
)

AI_SENDS = N(
    "Voici exactement ce qui sera envoyé à {service}, avec ton prompt d'analyse. Les "
    "secrets reconnus sont masqués, mais ce filtre peut en manquer."
)
AI_SENDS_FILE = N(
    "Seul ce texte sera envoyé à {service}. Les secrets reconnus sont masqués, mais ce "
    "filtre peut en manquer."
)
AI_DIGS = N(
    "L'IA pourra demander à lire des fichiers ou à lancer des commandes. Tu décideras "
    "à chaque fois. Pour commencer, voici ce qui sera envoyé à {service}, avec ton "
    "prompt d'analyse :"
)

AI_TALKS = N(
    "Écris ta question : elle partira vers {service} avec le texte ci-dessous. Les "
    "secrets reconnus sont masqués, mais ce filtre peut en manquer."
)
AI_JOINS = N(
    "Pour que l'IA sache de quoi tu parles, ce texte partira vers {service} avec ta "
    "question. Les secrets reconnus sont masqués, mais ce filtre peut en manquer."
)

AI_SEES = N(
    "Voici exactement l'image qui sera envoyée à {service}, pour le modèle {model}. "
    "Rien n'y est masqué tout seul : trace un rectangle pour la recadrer ou cacher un "
    "mot de passe, un message, un nom."
)
AI_SEES_AGAIN = N(
    "L'image partira aussi, et restera dans la conversation tant que tu ne la fermes "
    "pas. Michel ne l'écrit pas sur le disque."
)

VOICE_GOES = N(
    "Ta voix sera envoyée à {address} pour devenir du texte. Un son ne peut pas être "
    "masqué : tout ce que capte le micro partira. Il ne s'ouvre que si tu cliques, "
    "s'arrête après une minute, et rien n'est écrit sur le disque. Tu reliras le texte "
    "avant de l'envoyer. Je ne redemanderai que si l'adresse change."
)

SPEECH_GOES = N(
    "Le texte des réponses que tu écoutes sera envoyé à {address} pour devenir une "
    "voix. Les secrets reconnus sont masqués, mais ce filtre peut en manquer. Je ne "
    "redemanderai que si l'adresse change."
)

NO_TRACE = N(
    "Attention : le journal ne peut pas s'écrire ({why}). Cette action ne laissera pas "
    "de trace."
)

# Demandes qui ouvrent autre chose au lieu de répondre dans la conversation.
_OPENS = {"window", "capture", "chats", "settings", "usage", "processes"}
_HEIGHT, _TALL = 400, 600  # la conversation, puis avec une image à relire
FORGET = 30 * 60  # secondes : ensuite, une nouvelle conversation commence


def greeting(hour: int) -> str:
    return t("Bonsoir") if hour >= 18 or hour < 5 else t("Bonjour")


def _moment(when: float) -> str:
    """« 18:06 », avec la date si ce n'est pas aujourd'hui."""
    moment = datetime.fromtimestamp(when)
    today = datetime.now().date()
    if moment.date() == today:
        return f"{moment:%H:%M}"
    return f"{day(moment, year=moment.year != today.year)} {moment:%H:%M}"


def is_image(event: Event) -> bool:
    """Un fichier image, que l'IA pourrait regarder."""
    known = Path(event.subject).suffix.lower() in SUFFIXES
    return event.kind == "fichier" and known and not event.quarantined


def badges(event: Event) -> list[tuple[str, str, str]]:
    """Score gardé par Michel, puis note de l'IA : (style, texte, bulle d'aide)."""
    confidence = t("Confiance {n}/100", n=event.trust)
    found = [(_STATES[event.level][0], confidence, "")]
    if event.ai_trust is not None:
        level = replace(event, trust=event.ai_trust, unknown=False).level
        label = t("IA {n}/100", n=event.ai_trust)
        found.append((_STATES[level][0], label, note(event)))
    elif event.spent:
        found.append(("", t("IA : pas de note"), note(event)))
    return found


def badge_row(shown) -> Adw.WrapBox:
    row = Adw.WrapBox(child_spacing=6, line_spacing=6)
    for style, text, tip in shown:
        label = Gtk.Label(label=clean(text), css_classes=["badge"])
        if style:
            label.add_css_class(style)
        if tip:
            label.set_tooltip_text(clean(tip))
        row.append(label)
    row.set_visible(bool(shown))
    return row


def only_image(clipboard: Gdk.Clipboard) -> bool:
    formats = clipboard.get_formats()
    names = formats.get_mime_types() or []
    text = formats.contain_gtype(str) or any(n.startswith("text/plain") for n in names)
    image = any(name.startswith("image/") for name in names)
    return image and not text


def _sentence(text: str) -> str:
    text = clean(text)
    return text[:1].upper() + text[1:]


class Bar(Gtk.ApplicationWindow):  # Adw impose 200 px de haut
    def __init__(
        self,
        application: Adw.Application,
        brain: Brain,
        voice: Voice,
        speech: Speech,
    ):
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
        self._app = application
        self._brain = brain
        self._voice = voice
        self._speech = speech
        self._request = 0
        self._reply: Reply | None = None  # dernière réponse de l'IA
        self._pending: Gtk.Button | None = None  # accord attendu
        self._asked: dict | None = None  # cette demande, pour le journal
        self._typed = False  # « oui » ou « non » est écrit, pas cliqué
        self._refusal: Gtk.Button | None = None  # son bouton de refus
        self._details: list[Gtk.Widget] = []
        self._decision: list[Gtk.Widget] = []
        self._passing = False  # le dernier message annonce seulement une attente
        self._subject: Event | None = None  # verdict affiché en dernier
        self._context: Inquiry | None = None  # ce qui partira avec la question
        self._writer: object = None  # réponse en train d'arriver
        self._live = False  # le dernier message est cette réponse, encore incomplète
        self._aim: float | None = None  # position choisie par Michel dans le fil
        self._running = False  # une commande autorisée est en cours
        self._case: tuple | None = None  # élément de l'analyse approfondie
        self._closed = time.monotonic()
        self._last: Gtk.Widget | None = None
        self._exchange: Gtk.Box | None = None  # une question et ses réponses
        self.chat: Chat | None = None  # conversation affichée
        self._listing = False  # la liste des conversations est affichée
        self._inviting = False  # la réponse affichée propose de régler l'IA
        # Dernière image analysée, en mémoire seulement : (numéro, image envoyée).
        self._seen: tuple | None = None

        self.orb = Gtk.Box(valign=Gtk.Align.CENTER, css_classes=["orb"])
        self.show_icon()
        self.entry = Gtk.Entry(hexpand=True)
        self.entry.connect("activate", self._on_activate)
        line = Gtk.Box(spacing=10)
        line.append(self.orb)
        line.append(self.entry)
        self.entry.get_delegate().connect("paste-clipboard", self._on_paste)
        self.dictation = Dictation(
            voice, self.entry, self._occupied, self._ask_voice, self._hush
        )
        self.aloud = Aloud(
            speech, self._listening, self._ask_speech, self.dictation.tell
        )
        line.append(self.dictation.button)
        self.camera = Gtk.Button(
            icon_name="camera-photo-symbolic",
            tooltip_text=t("Capturer l'écran pour l'analyser"),
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "circular"],
        )
        self.camera.connect("clicked", lambda _button: self._app.capture())
        line.append(self.camera)
        self.menu = Gtk.Popover(css_classes=["menu"])
        entries = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.menu.set_child(entries)
        self.clear_button, self.history_button, *_ = buttons = [
            self._menu_entry(icon, title, callback)
            for icon, title, callback in (
                ("edit-clear-all-symbolic", t("Nouvelle conversation"), self.clear),
                (
                    "document-open-recent-symbolic",
                    t("Conversations"),
                    self.show_history,
                ),
                ("security-high-symbolic", t("Vérifier"), self._leave),
                ("view-list-symbolic", t("Processus"), self._show_processes),
                (
                    "utilities-system-monitor-symbolic",
                    t("Consommation"),
                    lambda: self._show_settings("usage"),
                ),
                (
                    "text-x-generic-symbolic",
                    t("Journal de sécurité"),
                    lambda: self._show_settings("journal"),
                ),
                ("emblem-system-symbolic", t("Réglages"), self._show_settings),
            )
        ]
        for button in buttons:
            entries.append(button)
        self.version = Gtk.Label(
            label=f"Michel {__version__}",
            margin_top=6,
            margin_bottom=4,
            css_classes=["dim-label", "caption"],
        )
        entries.append(self.version)
        self.menu_button = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            tooltip_text=t("Menu"),
            popover=self.menu,
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "circular"],
        )
        line.append(self.menu_button)
        self.close_button = Gtk.Button(
            icon_name="window-close-symbolic",
            tooltip_text=t("Fermer la barre (Échap). Michel reste en arrière-plan."),
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "circular"],
        )
        self.close_button.connect("clicked", lambda _button: self.set_visible(False))
        line.append(self.close_button)

        self.thread = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_end=10
        )
        self.scroll = Gtk.ScrolledWindow(
            child=self.thread,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            max_content_height=_HEIGHT,
            margin_top=12,
        )
        self.scroll.get_vadjustment().connect("changed", self._show_last)
        self.revealer = Gtk.Revealer(
            child=self.scroll, transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN
        )

        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            margin_top=16,
            margin_bottom=16,
            margin_start=18,
            margin_end=18,
        )
        self.hints = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, margin_top=8, visible=False
        )
        self.entry.connect("changed", self._suggest)
        box.append(line)
        box.append(self.dictation.status)
        if warning := system().warning:
            box.append(self._label("warning", warning))
        box.append(self.hints)
        box.append(self.revealer)
        self.set_child(Gtk.WindowHandle(child=box))

        tab = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        tab.connect("key-pressed", self._on_tab)
        self.entry.add_controller(tab)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self.connect("hide", self._on_hide)
        self._height = 0
        self.connect("realize", self._on_realize)
        self.clear()

    def _on_realize(self, _window) -> None:
        self._height = 0
        self.get_surface().connect("layout", self._on_layout)

    def _on_layout(self, _surface, width: int, height: int) -> None:
        """Le haut ne bouge pas : le bouton visé reste sous la souris."""
        before, self._height = self._height, height
        if before and before != height:
            system().keep_top(width, height, height - before)

    def _menu_entry(self, icon: str, title: str, callback) -> Gtk.Button:
        content = Gtk.Box(spacing=12)
        content.append(Gtk.Image(icon_name=icon))
        content.append(Gtk.Label(label=title, xalign=0))
        button = Gtk.Button(child=content, css_classes=["flat", "entry"])

        def clicked(_button) -> None:
            self.menu.popdown()
            callback()

        button.connect("clicked", clicked)
        return button

    def _show_processes(self) -> None:
        self.set_visible(False)
        self._app.open_processes()

    def _show_settings(self, page: str = "") -> None:
        self.set_visible(False)
        self._app.open_settings(page, True)

    @staticmethod
    def _label(css: str, text: str = "") -> Gtk.Label:
        label = Gtk.Label(
            label=text, xalign=0, wrap=True, max_width_chars=60, css_classes=[css]
        )
        label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        return label

    def toggle(self) -> None:
        """Raccourci : ouvre la barre, la ramène devant, ou la ferme si elle y est."""
        front = self.is_active() or self.menu.get_visible()
        if self.get_visible():
            self.set_visible(False)
            if front:
                return
            # Cachée puis rouverte : sous Wayland, c'est le moyen sûr de passer devant.
        self.back()

    def back(self) -> None:
        """Rouvre la barre, avec la conversation en cours si elle est récente."""
        if self._inviting and self._last and self._brain.configured:
            self._remove_last()
            self._inviting = False
        old = time.monotonic() - self._closed > FORGET
        if not self._running and (old or not self.thread.get_first_child()):
            self.clear()
            if not self._brain.configured and not settings.load().ai_declined:
                self._invite(t("Veux-tu me brancher une IA ?"), decline=True)
        self.dictation.refresh()
        self.aloud.refresh()
        self.present()
        self.entry.grab_focus()

    def clear(self) -> None:
        """Commence une nouvelle conversation."""
        if self._running:
            return
        self._request += 1
        self.aloud.stop()
        self._answered("closed")
        self._show_thread()
        self._reply = self._pending = self._last = self.chat = self._case = None
        self._exchange = None
        self._subject = self._context = self._seen = None
        self._inviting = self._passing = self._live = False
        while child := self.thread.get_first_child():
            self.thread.remove(child)
        self._state("")
        self.revealer.set_reveal_child(False)
        self.clear_button.set_visible(False)
        hello = greeting(datetime.now().hour)
        self.entry.set_placeholder_text(
            t("{hello}, je vérifie quoi pour toi ?", hello=hello)
        )
        self.entry.grab_focus()

    def _on_hide(self, *_args) -> None:
        self._closed = time.monotonic()
        self.dictation.cancel()
        self.aloud.stop()

    def _invite(self, title: str, decline: bool = False) -> None:
        buttons = [(t("Configurer l'IA"), lambda: self._show_settings("ai"))]
        if decline:
            buttons.append((t("Sans IA"), self._decline))
        self.say(title, t(AI_NEEDS), buttons=buttons, keep=False)
        self._inviting = self._passing = True

    def _decline(self) -> None:
        current = settings.load()
        current.ai_declined = True
        try:
            settings.save(current)
        except OSError as error:
            self._failed(str(error))
            return
        self.say(t("D'accord, sans IA."), t(_HELP), keep=False)

    def _on_key(self, _controller, key, _code, _state) -> bool:
        if key == Gdk.KEY_Escape:
            if self.dictation.cancel() or self.aloud.stop():
                return True  # la barre reste ouverte
            self.set_visible(False)
            return True
        return False

    def _state(self, name: str) -> None:
        self.orb.set_css_classes(["orb", name] if name else ["orb"])

    def show_icon(self) -> None:
        """Applique l'icône choisie dans les réglages."""
        icon.fill(self.orb, settings.load().icon, self._app.data_dir)

    # Conversation

    def _on_activate(self, _entry) -> None:
        if self.dictation.listening:
            self.dictation.finish()  # Entrée finit la dictée, sans rien envoyer
            return
        text = self.entry.get_text().strip()
        if not text or self._running or self.dictation.waiting:
            return
        if self._pending and self._decided(text):
            return
        command = slash.parse(text)
        if command or self._mistyped(text):
            self._request += 1
            self.entry.set_text("")
            self._slash(*command or ("unknown", text))
            return
        self._request += 1
        if self._context:  # l'utilisateur a choisi d'en discuter
            self.entry.set_text("")
            self._discussed(text, self._context)
            return
        intent, content = understand(text)
        opens = intent in {
            "window",
            "capture",
            "chats",
            "settings",
            "usage",
            "processes",
        }
        if intent == "unknown" and not self._brain.configured:
            self._invite(t("Il me faut une IA pour répondre à ça."))
            return  # la question reste dans le champ, prête à être posée
        self.entry.set_text("")
        subject = self._subject
        if not opens:
            self._mine(text)
        if intent == "window":
            self._leave()
        elif intent == "capture":
            self._app.capture()
        elif intent == "chats":
            self.show_history()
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
        elif self._brain.enabled and subject:
            self._join(subject, text)
        elif self._brain.enabled:
            self._question(text)
        else:
            self.say(t("Je n'ai pas compris."), t(_HELP))

    def _question(self, text: str, about: Inquiry | None = None) -> None:
        previous = self._reply
        write = self._writing()
        self._think(
            lambda: self._brain.chat(text, previous, write, about), self._chatted
        )

    # Dicter

    def _occupied(self) -> str:
        """Ce qui empêche d'ouvrir le micro."""
        if self._pending or self._app.asking:
            return t("Réponds d'abord à ma demande : le micro reste coupé.")
        if self._running or self.orb.has_css_class("thinking"):
            return t("Je termine d'abord ce que je fais.")
        return ""

    def _ask_voice(self) -> None:
        """La première fois, dit où part la voix et attend l'accord."""
        address = self._voice.address

        def accept() -> None:
            try:
                self._voice.agree(address)
            except OSError as error:
                self._failed(str(error))
                return
            self.say("", t("D'accord, ta voix ira à cette adresse."), keep=False)
            self._passing = True
            self.dictation.listen()

        def refuse() -> None:
            self.say("", t("D'accord, le micro reste coupé."), keep=False)

        text = t(VOICE_GOES, address=address)
        self.say(t("Envoyer ta voix à ce service ?"), text, keep=False)
        self._wait_consent(
            [(t("Accepter et parler"), accept), (t("Annuler"), refuse)], address=address
        )

    # Lire à voix haute

    def _hush(self) -> None:
        self.aloud.stop()

    def _listening(self) -> str:
        """Ce qui empêche Michel de parler."""
        if self.dictation.listening:
            return t("Le micro est ouvert : finis d'abord ta dictée.")
        return ""

    def _ask_speech(self, read: Callable[[], None]) -> None:
        """La première fois, dit où part le texte et attend l'accord."""
        if self._pending or self._running or self.orb.has_css_class("thinking"):
            self.dictation.tell(t("Finissons d'abord ce qui est en cours."))
            return
        address = self._speech.address

        def accept() -> None:
            try:
                self._speech.agree(address)
            except OSError as error:
                self._failed(str(error))
                return
            self.say("", t("D'accord, le texte ira à cette adresse."), keep=False)
            read()

        def refuse() -> None:
            self.say("", t("D'accord, je n'envoie rien."), keep=False)

        text = t(SPEECH_GOES, address=address)
        self.say(t("Envoyer le texte à ce service ?"), text, keep=False)
        self._wait_consent(
            [(t("Accepter et lire"), accept), (t("Annuler"), refuse)], address=address
        )

    # Discuter d'une analyse : elle ne part avec la question qu'une fois montrée

    def discuss(self, event: Event, facts=None) -> None:
        """Depuis la fenêtre."""
        if self._running:
            return
        self._request += 1
        self._mine(t("Discuter de : {subject}", subject=event.subject))
        self._open_talk(event, facts)

    def _open_talk(self, event: Event, facts=None) -> None:
        """Montre ce qui partira, et attend la question."""
        shown = self._show_text(t("Que veux-tu savoir ?"), AI_TALKS, event, facts)
        if not shown:
            return
        self._context, box = shown
        self._add_buttons([(t("Annuler"), self._keep_private)])
        self._details = [box, self.buttons]
        self._decision = [self.title_label, self.text_label]
        self.entry.grab_focus()

    def _discussed(self, text: str, about: Inquiry) -> None:
        word = text.casefold().strip(" .!")
        if word in meta("_no"):
            self._keep_private()
        elif word not in meta("_yes"):  # « oui » : on attend encore la question
            self._mine(text)
            self._question(text, about)

    def _join(self, event: Event, text: str) -> None:
        """Question posée juste après un verdict : propose de l'envoyer avec."""
        title = t("Envoyer cette analyse avec ta question ?")
        shown = self._show_text(title, AI_JOINS, event)
        if not shown:
            return
        about, box = shown

        def send(inquiry: Inquiry | None) -> None:
            self._wait(t("L'IA réfléchit…"))
            self._question(text, inquiry)

        buttons = [
            (t("Envoyer"), lambda: send(about)),
            (t("Annuler"), self._keep_private),
            (t("Ma question seule"), lambda: send(None)),
        ]
        self._wait_consent(buttons, hidden=[box], **journal.about(event))

    def _go_on(self) -> None:
        """Après une enquête, l'IA a déjà tout en mémoire."""
        text = t("L'IA se souvient de son enquête.")
        self.say(t("Que veux-tu savoir ?"), text, keep=False)
        self.entry.grab_focus()

    # Commandes « / »

    def _suggest(self, _entry) -> None:
        found = slash.suggest(self.entry.get_text())
        while child := self.hints.get_first_child():
            self.hints.remove(child)
        for key, name, role in found:
            content = Gtk.Box(spacing=12)
            content.append(Gtk.Label(label=name, xalign=0, width_chars=12))
            content.append(self._label("dim-label", role))
            button = Gtk.Button(child=content, css_classes=["flat", "entry"])
            button.connect("clicked", lambda _, k=key: self._picked(k))
            self.hints.append(button)
        self.hints.set_visible(bool(found))
        self.revealer.set_visible(not found)  # la place de la conversation

    def _picked(self, key: str) -> None:
        self.entry.set_text(f"/{key}")
        self.entry.emit("activate")
        self.entry.grab_focus()

    def _on_tab(self, _controller, key, _code, _state) -> bool:
        found = slash.suggest(self.entry.get_text())
        if key != Gdk.KEY_Tab or not found:
            return False
        self.entry.set_text(f"{found[0][1]} ")
        self.entry.set_position(-1)
        return True

    @staticmethod
    def _mistyped(text: str) -> bool:
        """« /usgae » : ni une commande, ni un chemin. À ne pas envoyer à l'IA."""
        word = text.split()[0]
        return bool(re.fullmatch(r"/\w*", word)) and not Path(word).exists()

    def _slash(self, key: str, argument: str) -> None:
        opens = {
            "new": self.clear,
            "history": self.show_history,
            "check": self._leave,
            "capture": self._app.capture,
            "processes": self._show_processes,
            "journal": lambda: self._show_settings("journal"),
            "settings": self._show_settings,
        }
        if key in opens:
            opens[key]()
            return
        name = next((t(n) for k, n, _ in slash.COMMANDS if k == key), "")
        self._mine(f"{name} {argument}".strip(), keep=False)
        if key == "usage":
            self._show_usage()
        elif key == "model":
            self._think(
                lambda: self._find_models(argument),
                lambda found: self._show_models(argument, *found),
            )
        else:
            unknown = t("Je ne connais pas cette commande.")
            title = t("Voici ce que je sais faire.") if key == "help" else unknown
            lines = [f"{t(name)} : {t(role)}" for _, name, role in slash.COMMANDS]
            help_text = [t(_HELP)] if key == "help" else []
            self.say(title, "\n".join([*help_text, *lines]), keep=False)

    def _show_usage(self) -> None:
        usage = self._app.usage
        here = self.chat.total if self.chat else Total()
        lines = [
            (t("Cette conversation"), here),
            (t("Aujourd'hui"), usage.total(1)),
            (t("30 derniers jours"), usage.total(30)),
            (t("Depuis le début"), usage.total()),
        ]
        text = "\n".join(f"{name} : {describe(total)}" for name, total in lines)
        details = (t("Détails"), lambda: self._show_settings("usage"))
        self.say(t("Consommation"), text, buttons=[details], keep=False)

    def _find_models(self, wanted: str) -> tuple[list[Model], str]:
        """Modèles qui contiennent `wanted`, et l'erreur si la liste manque."""
        try:
            models = self._brain.models()
        except LLMError as error:
            if not wanted:
                raise
            return [Model(wanted)], str(error)
        exact = [m for m in models if m.name.casefold() == wanted.casefold()]
        return exact or [
            m for m in models if wanted.casefold() in m.name.casefold()
        ], ""

    def _show_models(self, wanted: str, models: list[Model], error: str) -> None:
        if wanted and len(models) == 1:
            self._use_model(models[0], error)
            return
        now = settings.load().model or t("aucun")
        if not models:
            text = t("Aucun modèle ne contient « {name} ».", name=wanted)
            self.say(t("Modèle actuel : {name}", name=now), text, keep=False)
            return
        text = t("Choisis-en un, ou écris une partie de son nom après la commande.")
        self.say(t("Modèle actuel : {name}", name=now), text, keep=False)
        self._passing = True  # la liste s'efface une fois le choix fait
        after = self.text_label
        for model in models[:30]:
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            content.append(self._label("body", clean(model.name)))
            if model.facts:
                content.append(self._label("dim-label", clean(model.facts)))
            button = Gtk.Button(child=content, css_classes=["flat", "entry"])
            button.connect("clicked", lambda _, m=model: self._use_model(m))
            self._last.insert_child_after(button, after)
            after = button
        if len(models) > 30:
            more = t("{n} autres : précise le nom.", n=len(models) - 30)
            self._last.insert_child_after(self._label("dim-label", more), after)

    def _use_model(self, model: Model, error: str = "") -> None:
        if self._running:
            return
        current = settings.load()
        # L'ancien prix ne vaut plus rien, sauf si on garde le même modèle.
        same = (current.price_sent, current.price_received)
        kept = same if model.name == current.model else (0.0, 0.0)
        sent, received = model.price or kept
        try:
            settings.save(
                replace(
                    current,
                    model=model.name,
                    price_sent=sent,
                    price_received=received,
                    enabled=current.enabled or not current.model,
                )
            )
        except OSError as failure:
            self._failed(str(failure))
            return
        notes = []
        if error:
            notes.append(t("Nom non vérifié : {error}", error=error))
        if not settings.load().price:
            notes.append(
                t("Son prix est inconnu : tu peux le saisir dans les réglages.")
            )
        if not settings.load().enabled:
            notes.append(t("L'IA est désactivée dans les réglages."))
        title = t("Modèle utilisé : {name}", name=model.name)
        self.say(title, "\n".join(notes), keep=False)

    def alert(self, event: Event) -> None:
        """Montre l'élément d'une notification."""
        if self._running:
            self._leave(event)
            return
        self._request += 1
        self._mine(t("Presse-papier"))
        self.answer(event)

    def check_clipboard(self) -> None:
        """Analyse la dernière copie, dès que la barre a le droit de la lire."""
        if self._running:
            return
        self._request += 1
        request = self._request
        if self.is_active():
            self._mine(t("Presse-papier"))
            self._read_clipboard()
            return

        # Wayland ne montre la copie récente qu'à la fenêtre active.
        def ready(*_args) -> None:
            if request != self._request:  # autre chose a été demandé entre-temps
                self.disconnect(handler)
            elif self.is_active():
                self.disconnect(handler)
                self.check_clipboard()

        def remind() -> None:
            if request == self._request:
                self.say(
                    t("Clique sur la barre pour que je lise ta copie."), keep=False
                )
                self._passing = True

        handler = self.connect("notify::is-active", ready)
        GLib.timeout_add(800, remind)

    def _read_clipboard(self) -> None:
        if only_image(self.get_clipboard()):
            self._copied_image(asked=True)
            return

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
                self._writer = None
                callback(value)

        def target():
            try:
                value = work()
            except Exception as error:  # affiché à l'utilisateur
                GLib.idle_add(finish, self._failed, str(error))
            else:
                GLib.idle_add(finish, done or self.answer, value)

        threading.Thread(target=target, daemon=True).start()

    def _writing(self):
        """Fonction qui affiche la réponse au fur et à mesure, depuis un autre fil."""
        request, latest = self._request, [""]

        def show() -> None:
            text, latest[0] = latest[0], ""
            if self._writer is not write or request != self._request:
                return
            if self._live:
                self.text_label.set_label(_sentence(text))
            else:
                self.say("", text, "thinking", keep=False)
                self._live = self._passing = True

        def write(text: str) -> bool:
            waiting = bool(latest[0])
            latest[0] = text
            if not waiting:  # au plus 20 fois par seconde
                GLib.timeout_add(50, show)
            return request == self._request

        self._writer = write
        return write

    def _failed(self, error: str) -> None:
        self._running = False
        self.say(t("Je n'y arrive pas."), error)

    def _chatted(self, reply: Reply) -> None:
        self._running = False
        self._reply = reply
        self._keep(reply)
        if reply.path:
            self._think(
                lambda: self._brain.excerpt(reply.path),
                lambda text: self._offer(reply, text),
            )
        elif reply.deep and reply.text and not reply.command and self._case:
            self._conclude(reply)
        elif reply.command:
            action = actions_for(analyse_command(reply.command))[0]
            self._ask(action, reply)
        else:
            text = reply.text[:8000] or t("Le service n'a rien répondu.")
            if self._live:  # déjà à l'écran : la complète sans la déplacer
                self.text_label.set_label(_sentence(text))
                self.time_label.set_label(_moment(time.time()))  # heure de la fin
                self._live = self._passing = False
                self._state("")
                self._set_spent(reply.spent)
                self._log(MICHEL, "", text, reply.spent)
                self.aloud.show(self.listen_button)
            else:
                self.say("", text, spent=reply.spent)
            self.aloud.automatic(self.listen_button)

    # Commande : rien ne part sans un clic sur « Autoriser », ou un « oui » écrit

    def _ask(self, action: Action, reply: Reply | None = None) -> None:
        """Montre la commande exacte et attend l'accord."""
        if self._running:
            return
        event = action.event
        text = reply.text if reply else ""
        state = _STATES[event.level][0]
        title = t("Veux-tu exécuter une commande ?")
        spent = reply.spent if reply else None
        rated = badges(event)
        self.say(title, text, state, keep=False, spent=spent, badges=rated)
        self._log(MICHEL, title, f"{text}\n{event.subject}".strip(), spent, rated)
        command = self._label("monospace", clean(event.subject))
        command.add_css_class("card")
        command.add_css_class("command")
        extra = [command, self._label("dim-label", _sentence(t(event.reasons[0])))]
        if reply:
            note = t(
                "Le résultat sera envoyé à l'IA. Les secrets reconnus sont masqués, "
                "mais ce filtre peut en manquer."
            )
            extra.append(self._label("dim-label", note))
        check = None
        if action.risky:
            extra.append(
                self._label("error", t("Attention : {risk}.", risk=action.warning))
            )
            check = Gtk.CheckButton(label=t("J'ai compris le risque"))
            extra.append(check)
        traced = journal.ready()
        if not traced:
            extra.append(self._label("error", t(NO_TRACE, why=journal.problem())))
        for child in extra:
            self._last.insert_child_after(child, self.buttons.get_prev_sibling())
        allowed = (t("Autoriser"), lambda: self._allow(action, reply, not traced))
        buttons = [allowed, *self._refusals(reply, self._refuse)]
        about = {**journal.about(event), "action": action.name, "by_ai": bool(reply)}
        self._wait_consent(buttons, [command], extra[1:], **about)
        if check:
            allow = self._pending
            allow.set_sensitive(False)
            check.connect("toggled", lambda c: allow.set_sensitive(c.get_active()))

    def _decided(self, text: str) -> bool:
        """« oui » ou « non » écrit pendant une demande d'accord."""
        word = text.casefold().strip(" .!")
        if word in meta("_no"):
            self.entry.set_text("")
            self._typed = True
            self._refusal.emit("clicked")
            return True
        if word in meta("_yes"):
            if self.dictation.spoken:
                self.entry.set_text("")
                self.dictation.tell(
                    t("Un accord ne se dicte pas : clique, ou écris « oui ».")
                )
                return True
            # Bouton bloqué : la case du risque n'est pas cochée.
            if self._pending.get_sensitive():
                self.entry.set_text("")
                self._typed = True
                self._pending.emit("clicked")
            return True
        return False

    def _refuse(self) -> None:
        self.say("", t("D'accord, je ne lance rien."))

    def _allow(self, action: Action, reply: Reply | None, untraced: bool) -> None:
        event = action.event
        self._app.grant(action, reply.question if reply else "", untraced)
        self.say("", t("Commande en cours…"), keep=False)
        self._passing = True
        self._running = True
        if reply:  # lancée : même sans analyse, elle n'attend plus d'accord
            self._reply = replace(reply, command="")
            self._keep(self._reply)

        def executed(output: str) -> None:
            self._app.record(event, output)
            if reply:
                self._replace(t("L'IA lit le résultat…"))
                write = self._writing()
                self._think(lambda: self._brain.follow(reply, output, write), followed)
                return
            self._running = False
            title, _, text = output.partition("\n")
            details = (t("Détails"), lambda: self._leave(event))
            self.say(title, buttons=[details], keep=False)
            self.text_label.set_label(clean(text[:4000]))  # tel quel
            self.text_label.set_visible(bool(text))
            self._log(MICHEL, title, text[:4000])
            self.aloud.show(self.listen_button)

        def followed(following: Reply) -> None:
            more = t("Il me faut autre chose pour répondre.")
            self._app.record(
                event,
                answer=more if following.command or following.path else following.text,
            )
            self._chatted(following)

        self._think(lambda: self._app.execute(action), executed)

    def answer(self, event: Event, explored: bool = False) -> None:
        """`explored` : l'IA vient d'enquêter dans cette conversation."""
        state, sentence = _STATES[event.level]
        if event.kind == "image" and event.level == "inconnu":
            sentence = N("Rien d'inquiétant à l'image, mais elle ne prouve rien.")
        reasons = event.opinion or " · ".join(t(r) for r in event.reasons[:2])
        buttons = [(t("Détails"), lambda: self._leave(event))]
        for action in actions_for(event):
            here = action.name == "run"
            act = self._ask if here else lambda a: self._leave(event, a)
            buttons.append((f"{action.label}…", lambda a=action, act=act: act(a)))
        if self._brain.ready and is_image(event):
            path = Path(event.subject)
            buttons.append((t("Montrer l'image à l'IA…"), lambda: self.look(path)))
        if self._brain.can_advise(event):
            buttons.append((t("Demander à l'IA…"), lambda: self._consult(event)))
        if self._brain.ready and event.kind not in {"processus", "image"}:
            deep = (t("Analyse approfondie…"), lambda: self.investigate(event))
            buttons.append(deep)
        if self._brain.ready:
            talk = self._go_on if explored else lambda: self._open_talk(event)
            buttons.append((t("En discuter…"), talk))
        self.say(
            t(sentence),
            reasons,
            state,
            buttons,
            spent=event.spent,
            badges=badges(event),
        )
        self._subject = None if explored else event
        self.aloud.automatic(self.listen_button)

    def _consult(self, event: Event) -> None:
        """Avis de l'IA en un seul envoi."""

        def advised(new: Event) -> None:
            self._app.update(new)
            self.answer(new)

        def send(inquiry: Inquiry) -> None:
            self._wait(t("L'IA réfléchit…"))
            self._think(lambda: self._brain.opinion(event, inquiry), advised)

        self._show_inquiry(t("Demander à l'IA ?"), AI_SENDS, event, None, send)

    def _show_inquiry(self, title: str, note: str, event: Event, facts, send) -> None:
        """Montre ce qui partirait vers l'IA, et attend l'accord."""
        found = self._show_text(title, note, event, facts, self._brain.inquiry)
        if found:
            inquiry, shown = found
            stop = (t("Annuler"), self._keep_private)
            self._wait_consent(
                [(t("Envoyer"), lambda: send(inquiry)), stop],
                hidden=[shown],
                **journal.about(event),
            )

    def _show_text(
        self, title: str, message: str, event: Event, facts=None, build=None
    ) -> tuple[Inquiry, Gtk.Widget] | None:
        """Affiche exactement ce qui partirait vers l'IA."""
        if self._running:
            return None
        try:
            inquiry = (build or self._brain.discussion)(event, facts)
        except LLMError as error:
            self._failed(str(error))
            return None
        self.say(title, t(message, service=self._brain.service), keep=False)
        shown = self._excerpt(inquiry.text)
        if self._seen and self._seen[0] == event.id:
            inquiry = replace(inquiry, picture=self._seen[1])
            both = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            both.append(shown)
            both.append(self._label("dim-label", t(AI_SEES_AGAIN)))
            both.append(Canvas(decode(inquiry.picture.data)))
            self.scroll.set_max_content_height(_TALL)
            shown = both
        self._last.insert_child_after(shown, self.buttons.get_prev_sibling())
        return inquiry, shown

    def _excerpt(self, text: str) -> Gtk.Widget:
        content = self._label("monospace", clean(text))
        content.add_css_class("command")
        # GTK sous-estime la hauteur d'un texte replié : on compte les lignes.
        rows = sum(len(line) // 60 + 1 for line in text.splitlines()[:20])
        content.set_valign(Gtk.Align.START)
        return Gtk.ScrolledWindow(
            child=content,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            min_content_height=min(200, 24 + 19 * rows),
            max_content_height=200,
            css_classes=["card"],
        )

    def _wait_consent(self, buttons, greyed=(), hidden=(), **about) -> None:
        """Le premier bouton accepte, le deuxième refuse : « oui » et « non ».

        `about` : ce que le journal garde de la demande.
        """
        self.dictation.cancel()  # une voix ne donne jamais un accord
        self._asked = {"question": self.title_label.get_label(), **about}
        self._typed = False

        def noted(place: int, label: str, run) -> tuple:
            answer = ("yes", "no")[place] if place < 2 else "other"

            def decide() -> None:
                self._answered(answer, choice=label)
                run()

            return label, decide

        self._add_buttons([noted(n, *button) for n, button in enumerate(buttons)])
        self._pending = self.buttons.get_first_child()
        self._refusal = self._pending.get_next_sibling()
        # Une fois décidé, ce qui était demandé reste visible, mais grisé.
        self._details = [*hidden, self.buttons]
        self._decision = [self.title_label, self.text_label, *greyed, self.buttons]

    def _answered(self, answer: str, **more) -> None:
        """Note une seule fois ce que devient la demande en cours."""
        asked, self._asked = self._asked, None
        if asked:
            question = asked.pop("question")
            how = "typed" if self._typed else "click"
            journal.consent(question, answer, how, **asked, **more)

    def _keep_private(self) -> None:
        self.say("", t("D'accord, je n'envoie rien."))

    def _wait(self, text: str) -> None:
        self.say("", text, keep=False)
        self._passing = True

    # Images : l'IA ne les voit qu'après un accord donné devant l'image exacte

    @property
    def busy(self) -> bool:
        return self._running

    def _on_paste(self, text: Gtk.Text) -> None:
        if only_image(self.get_clipboard()):
            GObject.signal_stop_emission_by_name(text, "paste-clipboard")
            if not self._running:
                self._request += 1
                self._copied_image()

    def _copied_image(self, asked: bool = False) -> None:
        """`asked` : la demande est déjà dans la conversation."""
        name = t("Image copiée")
        mine = "" if asked else name
        if data := system().copied_image():
            self.captured(data, name=name, mine=mine)
            return

        def done(clipboard, result) -> None:
            try:
                data = clipboard.read_texture_finish(result).save_to_png_bytes()
            except (GLib.Error, AttributeError):
                self._failed(t("je n'arrive pas à lire cette image"))
                return
            self.captured(data.get_data(), name=name, mine=mine)

        self.get_clipboard().read_texture_async(None, done)

    def look(self, path: Path) -> None:
        """Montre une image déjà sur le disque."""
        if self._running:
            return
        self._request += 1
        self._think(
            lambda: load(path),
            lambda image: self._picture(image, path.name, "", path.name),
        )

    def captured(self, data: bytes, kept="", error="", name="", mine=None) -> None:
        """Résultat d'une capture. Tout est vide si elle est annulée."""
        if self._running:
            return
        self._request += 1
        if error:
            self._failed(error)
        elif not data:
            text = t("Tu peux aussi coller une image ici, ou écrire son chemin.")
            self.say(t("Pas de capture."), text, keep=False)
        else:
            try:
                image = decode(data)
            except BadImage as problem:
                self._failed(str(problem))
                return
            name = name or t("Capture d'écran")
            self._picture(image, name, kept, name if mine is None else mine)

    def _picture(self, image, name: str, kept: str, mine: str) -> None:
        if mine:
            self._mine(mine)
        if not self._brain.ready:
            text = t("Il faut une IA qui lit les images. Voici ce que tu as choisi.")
            configure = (t("Configurer l'IA"), lambda: self._show_settings("ai"))
            self._show_picture(t("Je ne peux pas l'analyser."), text, image, kept)
            self._add_buttons([configure])
            return
        self._wait(t("Je regarde si ton modèle lit les images…"))
        self._think(
            self._brain.sight, lambda sees: self._propose(image, name, kept, sees)
        )

    def _show_picture(self, title: str, text: str, image, kept: str) -> Editor:
        self.say(title, text, keep=False)
        editor = Editor(image)
        self._last.insert_child_after(editor, self.buttons.get_prev_sibling())
        # L'image et les boutons d'accord doivent se voir ensemble.
        self.scroll.set_max_content_height(_TALL)
        if kept:
            place = t("Ton système en a aussi gardé une copie : {path}", path=kept)
            note = self._label("dim-label", clean(place))
            self._last.insert_child_after(note, editor)
        return editor

    def _propose(self, image, name: str, kept: str, sees: bool | None) -> None:
        """`sees` : le modèle lit les images, ou None si on ne sait pas."""
        model = clean(self._brain.vision_model)
        if sees is False:
            text = t(
                "Le modèle {model} ne lit pas les images. Choisis-en un autre dans les "
                "réglages, puis recommence.",
                model=model,
            )
            self._show_picture(t("Je ne peux pas l'analyser."), text, image, kept)
            self._add_buttons([(t("Réglages"), self._show_settings)])
            return
        text = t(AI_SEES, service=self._brain.service, model=model)
        title, accept = t("Envoyer cette image à l'IA ?"), t("Envoyer")
        more = []
        if sees is None:
            title = t("Envoyer cette image quand même ?")
            accept = t("Envoyer quand même")
            unsure = t(
                "Je ne sais pas si le modèle {model} lit les images.", model=model
            )
            text = f"{unsure} {text}"
            trial = lambda: self._try_sight(editor.image, name, kept)  # noqa: E731
            more = [(t("Tester le modèle d'abord"), trial)]
        editor = self._show_picture(title, text, image, kept)
        send = (accept, lambda: self._send_picture(editor.image, name))
        stop = (t("Annuler"), self._keep_private)
        self._wait_consent(
            [send, stop, *more], hidden=[editor], kind="image", target=name
        )

    def _try_sight(self, image, name: str, kept: str) -> None:
        """Envoie une image fabriquée, jamais celle de l'utilisateur."""

        def tried(sees: bool) -> None:
            if sees:
                current = settings.load()
                try:
                    settings.save(replace(current, vision_checked=self._brain.viewer))
                except OSError:
                    pass  # l'essai sera seulement proposé à nouveau
            self._propose(image, name, kept, sees)

        self._wait(t("Je teste le modèle avec une image fabriquée…"))
        self._think(self._brain.try_sight, tried)

    def _send_picture(self, image, name: str) -> None:
        size = f"{image.get_width()} × {image.get_height()}"
        event = analyse_picture(f"{name} ({size})")

        def work():
            picture = export(image)
            inquiry = replace(self._brain.inquiry(event), picture=picture)
            return self._brain.opinion(event, inquiry), picture

        def advised(found) -> None:
            new, picture = found
            self._seen = new.id, picture
            self.answer(new)

        self._wait(t("L'IA regarde l'image…"))
        self._think(work, advised)

    # Analyse approfondie : l'IA demande, l'utilisateur accepte à chaque étape

    def investigate(self, event: Event, facts=None, done=None) -> None:
        """`done` reçoit le verdict final."""
        if self._running:
            return
        self._request += 1
        self._mine(t("Analyse approfondie : {subject}", subject=event.subject))

        def send(inquiry: Inquiry) -> None:
            self._case = event, done or self._app.update
            self._wait(t("L'IA commence son enquête…"))
            write = self._writing()
            self._think(
                lambda: self._brain.investigate(event, inquiry, write), self._chatted
            )

        title = t("Lancer une analyse approfondie ?")
        self._show_inquiry(title, AI_DIGS, event, facts, send)

    def _conclude(self, reply: Reply) -> None:
        event, done = self._case
        event = self._brain.conclude(event, reply)
        done(event)
        self.answer(event, explored=True)

    def _refusals(self, reply: Reply | None, refuse) -> list:
        if reply and reply.deep:
            skip = lambda: self._follow(reply, lambda w: self._brain.skip(reply, w))  # noqa: E731
            return [(t("Continuer sans"), skip), (t("Arrêter l'enquête"), refuse)]
        return [(t("Refuser"), refuse)]

    def _follow(self, reply: Reply, work) -> None:
        # La demande est traitée : elle n'attend plus d'accord.
        self._reply = replace(reply, command="", path="")
        self._keep(self._reply)
        self._wait(t("L'IA réfléchit…"))
        write = self._writing()
        self._think(lambda: work(write), self._chatted)

    def _offer(self, reply: Reply, text: str) -> None:
        """L'IA veut lire un fichier : montre exactement ce qui partirait."""
        title = t("L'IA veut lire un fichier")
        if reply.deep:
            title += f" ({reply.steps + 1}/{MAX_DEEP})"
        self.say(title, reply.text, "warning", keep=False, spent=reply.spent)
        self._log(MICHEL, title, f"{reply.text}\n{reply.path}".strip(), reply.spent)
        path = self._label("monospace", clean(reply.path))
        shown = self._excerpt(text)
        note = self._label("dim-label", t(AI_SENDS_FILE, service=self._brain.service))
        for child in (path, shown, note):
            self._last.insert_child_after(child, self.buttons.get_prev_sibling())
        send = lambda: self._follow(  # noqa: E731
            reply, lambda write: self._brain.follow(reply, text, write)
        )
        buttons = [(t("Envoyer"), send), *self._refusals(reply, self._keep_private)]
        about = {"kind": "fichier", "target": reply.path, "by_ai": True}
        self._wait_consent(buttons, [path], [shown, note], **about)

    def _remove_last(self) -> None:
        exchange = self._exchange
        exchange.remove(self._last)
        self._last = None
        if not exchange.get_first_child():
            self.thread.remove(exchange)
            self._exchange = None

    def _append(self, child: Gtk.Widget, new: bool = False) -> None:
        """Ajoute un message à l'échange en cours, ou à un nouveau, placé en haut."""
        self.aloud.stop()
        self._answered("closed")
        self._show_thread()
        # Un ancien bouton ne doit plus pouvoir agir sur une demande dépassée.
        if self._last and (self._pending or self._context):
            for old in self._decision:
                old.set_sensitive(False)
            for old in self._details:
                old.set_visible(False)
        if self._last and self._passing:
            self._remove_last()
        self._live = self._passing = False
        self._aim = None
        self.scroll.set_max_content_height(_HEIGHT)
        self._pending = self._subject = self._context = None
        self._inviting = False
        self._last = child
        if new or not self._exchange:
            self._exchange = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL,
                spacing=12,
                css_classes=["exchange"],
            )
            self.thread.prepend(self._exchange)
        self._exchange.prepend(child)  # le plus récent se lit en premier
        self.clear_button.set_visible(True)
        self.revealer.set_reveal_child(True)

    def _show_last(self, *_args) -> None:
        # Plus tard : les positions ne sont justes qu'une fois tout mis en place.
        GLib.idle_add(self._scroll_to_last, priority=GLib.PRIORITY_LOW)

    def _scroll_to_last(self) -> None:
        """Remonte au dernier message, sauf si tu as fait défiler toi-même."""
        adjustment = self.scroll.get_vadjustment()
        moved = self._aim is not None and abs(adjustment.get_value() - self._aim) > 1
        if not self._listing and not moved:
            adjustment.set_value(0)
            self._aim = 0.0

    # Historique des conversations

    def _log(
        self,
        who: str,
        title: str,
        text: str,
        spent: Spent | None = None,
        badges=(),
    ) -> None:
        self.chat = self.chat or Chat()
        self.chat.add(who, title, text, spent, badges)
        self._save()

    def _keep(self, reply: Reply) -> None:
        self.chat = self.chat or Chat()
        self.chat.remember(reply)
        self._save()

    def _save(self) -> None:
        if self.chat and settings.load().keep_chats:
            try:
                self._app.chats.save(self.chat)
            except OSError:
                pass  # disque plein : la conversation continue quand même

    def open_chat(self, chat: Chat) -> None:
        """Reprend une conversation. Ses anciens boutons ne reviennent pas."""
        if self._running:
            return
        self.clear()
        for line in chat.lines:
            if line.who == ME:
                self._mine(line.text, keep=False, when=line.when)
            else:
                self.say(
                    line.title,
                    line.text,
                    keep=False,
                    when=line.when,
                    spent=line.spent,
                    badges=line.badges,
                )
        self.chat, self._reply = chat, chat.reply
        self.entry.grab_focus()

    def _show_thread(self) -> None:
        if self._listing:
            self._listing = False
            self.scroll.set_child(self.thread)
            self.revealer.set_reveal_child(self.thread.get_first_child() is not None)

    def show_history(self) -> None:
        """Affiche la liste, ou revient à la conversation."""
        if self._listing:
            self._show_thread()
            return
        self._listing = True
        self._list_chats()
        self.revealer.set_reveal_child(True)

    def _list_chats(self) -> None:
        chats = self._app.chats.all()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.rows = []
        for chat in chats[:100]:
            title = Gtk.Label(
                label=clean(chat.title),
                xalign=0,
                hexpand=True,
                max_width_chars=40,
                ellipsize=Pango.EllipsizeMode.END,
            )
            date = self._label("dim-label", _moment(chat.updated))
            content = Gtk.Box(spacing=12)
            content.append(title)
            content.append(date)
            reopen = Gtk.Button(child=content, css_classes=["flat"], hexpand=True)
            reopen.connect("clicked", lambda _, c=chat: self.open_chat(c))
            row = Gtk.Box(spacing=6)
            row.append(reopen)
            row.append(
                self._delete_button(t("Supprimer"), lambda c=chat: self._drop(c))
            )
            box.append(row)
            self.rows.append(row)
        if chats:
            everything = self._delete_button(t("Tout supprimer"), self._drop)
            everything.set_halign(Gtk.Align.END)
            box.append(everything)
        else:
            box.append(self._label("dim-label", t("Aucune conversation gardée.")))
        self.scroll.set_child(box)

    @staticmethod
    def _delete_button(label: str, callback) -> Gtk.Button:
        """Demande confirmation : il faut cliquer deux fois."""
        button = Gtk.Button(label=label, css_classes=["flat"])

        def clicked(_button) -> None:
            if button.has_css_class("destructive-action"):
                callback()
                return
            button.set_css_classes(["destructive-action"])
            button.set_label(t("Confirmer"))

        button.connect("clicked", clicked)
        return button

    def _drop(self, chat: Chat | None = None) -> None:
        """Supprime une conversation, ou toutes."""
        if self._running:
            return
        try:
            if chat:
                self._app.chats.delete(chat)
            else:
                self._app.chats.clear()
        except OSError as error:
            self._failed(str(error))
            return
        if self.chat and (chat is None or chat.id == self.chat.id):
            self.clear()  # sinon elle serait enregistrée à nouveau
            self.show_history()
        else:
            self._list_chats()

    def _stamp(self, when: float | None) -> Gtk.Label:
        """Heure d'un message : maintenant par défaut, 0 si elle est inconnue."""
        when = time.time() if when is None else when
        label = self._label("caption", _moment(when))
        label.add_css_class("dim-label")
        label.set_visible(bool(when))
        return label

    def _mine(self, text: str, keep: bool = True, when: float | None = None) -> None:
        label = self._label("mine", clean(text[:500]))
        label.add_css_class("card")
        label.set_halign(Gtk.Align.END)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        box.append(label)
        stamp = self._stamp(when)
        stamp.set_halign(Gtk.Align.END)
        box.append(stamp)
        self._append(box, new=True)
        self.entry.set_placeholder_text(t("Continue la conversation"))
        if keep:
            self._log(ME, "", text)

    def say(
        self,
        title: str,
        text: str = "",
        state: str = "",
        buttons=(),
        keep: bool = True,
        when: float | None = None,
        spent: Spent | None = None,
        badges=(),
    ) -> None:
        """Ajoute une réponse de Michel à la conversation."""
        self._state(state)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=36)
        text = _sentence(text)
        self.title_label = self._label("heading", clean(title))
        self.title_label.set_visible(bool(title))
        self.text_label = self._label("body", text)
        self.text_label.set_visible(bool(text))
        self.text_label.set_selectable(True)
        self.buttons = Adw.WrapBox(child_spacing=8, line_spacing=8, margin_top=2)
        self.time_label = self._stamp(when)
        self.more = Gtk.MenuButton(
            icon_name="view-more-horizontal-symbolic",
            tooltip_text=t("Détails de la réponse"),
            css_classes=["flat", "more"],
        )
        self._set_spent(spent)
        foot = Gtk.Box(spacing=4)
        self.time_label.set_wrap(False)
        foot.append(self.time_label)
        foot.append(self.more)
        head = [title, *(label for _style, label, _tip in badges)]
        body = self.text_label
        self.listen_button = self.aloud.button(
            lambda: "\n".join([*head, body.get_label()])
        )
        foot.append(self.listen_button)
        self.badges = badge_row(badges)
        parts = (self.title_label, self.badges, self.text_label, self.buttons, foot)
        for child in parts:
            box.append(child)
        self._add_buttons(buttons)
        self._append(box)
        if keep or when is not None:  # ni une attente, ni une demande d'accord
            self.aloud.show(self.listen_button)
        if keep:
            self._log(MICHEL, title, text, spent, badges)

    def _set_spent(self, spent: Spent | None) -> None:
        """Remplit le menu « ⋯ » d'un message de l'IA."""
        self.more.set_visible(spent is not None)
        if spent is None:
            return
        counted = spent.sent + spent.received > 0
        missing = t("non fourni par le service")
        cost = t("inconnu") if spent.cost is None else money(spent.cost)
        grid = Gtk.Grid(
            column_spacing=16,
            row_spacing=6,
            margin_top=8,
            margin_bottom=8,
            margin_start=8,
            margin_end=8,
        )
        for index, (name, value) in enumerate(
            (
                (t("Modèle"), clean(spent.model)),
                (t("Tokens envoyés"), number(spent.sent) if counted else missing),
                (t("Tokens reçus"), number(spent.received) if counted else missing),
                (t("Coût estimé"), cost),
                (t("Durée"), t("{n} s", n=number(spent.seconds, 1))),
            )
        ):
            grid.attach(self._label("dim-label", name), 0, index, 1, 1)
            grid.attach(self._label("body", value), 1, index, 1, 1)
        self.more.set_popover(Gtk.Popover(child=grid))

    def _replace(self, text: str) -> None:
        self.text_label.set_label(text)
        self._state("thinking")

    def _add_buttons(self, buttons) -> None:
        for label, callback in buttons:
            button = Gtk.Button(label=label, css_classes=["pill"])
            button.connect("clicked", lambda _button, run=callback: run())
            self.buttons.append(button)
        self.buttons.set_visible(bool(buttons))

    def _leave(self, event: Event | None = None, action=None) -> None:
        self.set_visible(False)
        self._app.open_checks(event, action)
