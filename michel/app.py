"""Fenêtre de bureau (GTK4 / libadwaita).

Les textes analysés sont hostiles : ils passent par `clean` et ne sont jamais
interprétés comme du balisage.
"""

import os
import sys
import threading
from dataclasses import replace
from functools import partial
from pathlib import Path

if os.environ.get("GSK_RENDERER") == "cairo":
    # Sans accélération graphique, inutile d'en garder les bibliothèques en mémoire.
    os.environ.setdefault("GDK_DISABLE", "gl,vulkan")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from michel import (  # noqa: E402
    __version__,  # noqa: E402
    icon,
    journal,
    settings,
)
from michel.actions import (  # noqa: E402
    REMEMBERABLE,
    Action,
    ActionError,
    Gate,
    actions_for,
)
from michel.bar import (  # noqa: E402
    AI_NEEDS,
    AI_SENDS,
    NO_TRACE,
    Bar,
    badge_row,
    badges,
    is_image,
    only_image,
)
from michel.bar import CSS as BAR_CSS  # noqa: E402
from michel.chats import Chat, Chats  # noqa: E402
from michel.i18n import set_language, t  # noqa: E402
from michel.keys import Keys  # noqa: E402
from michel.llm import Brain, LLMError, known, note  # noqa: E402
from michel.models import Alert, Event  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.platforms.base import Unsupported  # noqa: E402
from michel.preferences import Preferences  # noqa: E402
from michel.process_view import ProcessView, details, facts  # noqa: E402
from michel.processes import Process  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.speech import Speech  # noqa: E402
from michel.usage import Usage  # noqa: E402
from michel.voice import Voice  # noqa: E402
from michel.watch import (  # noqa: E402
    ClipboardWatch,
    DownloadWatch,
    ProcessWatch,
    clipboard_message,
    file_message,
    process_message,
)

APP_ID = "io.github.mitchou10.Michel"
_STYLE = {
    "probablement légitime": ("success", "emblem-ok-symbolic"),
    "inconnu": ("neutral", "dialog-question-symbolic"),
    "douteux": ("warning", "dialog-warning-symbolic"),
    "dangereux": ("error", "dialog-error-symbolic"),
}

_CSS = """
.subject, .chart { padding: 12px; }
levelbar.success block.filled { background-color: @success_color; }
.neutral { color: @blue_3; }
levelbar.neutral block.filled { background-color: @blue_3; }
levelbar.warning block.filled { background-color: @warning_color; }
.icon-choice { padding: 5px; }
.icon-choice:checked { box-shadow: inset 0 0 0 2px @accent_color; }
levelbar.error block.filled { background-color: @error_color; }
"""


def _label(text: str, *classes: str, **properties) -> Gtk.Label:
    label = Gtk.Label(label=clean(text), xalign=0, wrap=True, **properties)
    label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    for name in classes:
        label.add_css_class(name)
    return label


def _row(title: str, **properties) -> Adw.ActionRow:
    # Le titre vient après use_markup=False : l'ordre compte pour GTK.
    row = Adw.ActionRow(use_markup=False, **properties)
    row.set_title(clean(title))
    return row


def _icon(event: Event, size: int) -> Gtk.Image:
    style, name = _STYLE[event.level]
    image = Gtk.Image(icon_name=name, pixel_size=size)
    image.add_css_class(style)
    return image


def _group(title: str, child: Gtk.Widget) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.append(_label(title, "heading"))
    box.append(child)
    return box


def _detail(
    event: Event, result: str, on_action, info=(), question="", answer="", extra=()
) -> Gtk.Widget:
    style = _STYLE[event.level][0]
    page = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL,
        spacing=24,
        margin_top=24,
        margin_bottom=24,
        margin_start=12,
        margin_end=12,
    )

    header = Gtk.Box(spacing=16)
    header.append(_icon(event, 48))
    titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    titles.append(_label(t(event.level).capitalize(), "title-1", style))
    titles.append(_label(f"{t(event.kind)} · {event.time}", "dim-label"))
    header.append(titles)
    page.append(header)

    if question:
        page.append(_group(t("Ta question"), _label(question)))
    if answer:
        page.append(_group(t("Réponse de l'IA"), _label(answer, selectable=True)))

    gauge = Gtk.LevelBar(min_value=0, max_value=100, value=event.trust)
    for offset in ("low", "high", "full"):
        gauge.remove_offset_value(offset)  # couleur unie, quel que soit le score
    gauge.add_css_class(style)
    gauge.set_hexpand(True)
    score = Gtk.Box(spacing=12)
    score.append(gauge)
    score.append(_label(f"{event.trust}/100", "numeric"))
    page.append(_group(t("Niveau de confiance"), score))

    subject = _label(event.subject, "monospace", "card", "subject", selectable=True)
    page.append(_group(t("Commande lancée") if info else t("Contenu analysé"), subject))

    if event.reasons:
        reasons = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        reasons.add_css_class("boxed-list")
        for reason in event.reasons:
            row = _row(t(reason), title_lines=0)
            reasons.append(row)
        page.append(_group(t("Pourquoi"), reasons))

    facts_shown = [*known(event), *info]
    if facts_shown:
        facts = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        facts.add_css_class("boxed-list")
        for name, value in facts_shown:
            row = _row(name, subtitle_lines=0, subtitle_selectable=True)
            row.set_subtitle(clean(value))
            row.add_css_class("property")
            facts.append(row)
        page.append(_group(t("Informations"), facts))

    if event.opinion:
        opinion = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        opinion.append(badge_row(badges(event)[1:]))
        for text in filter(None, (note(event), event.opinion)):
            opinion.append(_label(text))
        page.append(_group(t("Avis de l'IA"), opinion))

    if event.advice:
        page.append(_group(t("Conseil"), _label(t(event.advice))))

    buttons = Adw.WrapBox(child_spacing=12, line_spacing=12)
    for action in actions_for(event):
        button = Gtk.Button(label=f"{action.label}…")
        button.add_css_class("pill")
        button.connect("clicked", lambda _button, a=action: on_action(a))
        buttons.append(button)
    for label, callback in extra:
        button = Gtk.Button(label=label, css_classes=["pill"])
        button.connect("clicked", lambda _button, run=callback: run())
        buttons.append(button)
    page.append(buttons)

    if result:
        output = _label(result, "monospace", "card", "subject", selectable=True)
        page.append(_group(t("Résultat"), output))

    clamp = Adw.Clamp(child=page, maximum_size=640)
    return Gtk.ScrolledWindow(child=clamp, hscrollbar_policy=Gtk.PolicyType.NEVER)


def _data_dir() -> Path:
    return system().data_dir() / "michel"


class Window(Adw.ApplicationWindow):
    def __init__(
        self,
        application: Adw.Application,
        brain: Brain,
        data_dir: Path | None = None,
    ):
        super().__init__(
            application=application,
            title="Michel",
            default_width=940,
            default_height=680,
        )
        self._brain = brain
        self.gate = Gate(data_dir or _data_dir(), self._clear_clipboard)
        self.events: list[Event] = []
        self.results: dict[int, str] = {}
        self.stopped: set[int] = set()
        # Commandes proposées par l'IA dans la barre : la question, et sa réponse.
        self.questions: dict[int, str] = {}
        self.answers: dict[int, str] = {}
        self._current: tuple[Event, Process | None] | None = None
        self.dialog: Adw.AlertDialog | None = None  # dernière demande d'accord

        self._build()
        # Des signaux plutôt qu'un « setter » : le contenu change avec la langue.
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 640sp"))
        narrow.connect("apply", lambda _: self.split.set_collapsed(True))
        narrow.connect("unapply", lambda _: self.split.set_collapsed(False))
        self.add_breakpoint(narrow)
        self.set_size_request(360, 400)

        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self._on_drop)
        self.add_controller(drop)

        for index, event in enumerate(self.gate.quarantined(), 1):
            # Identifiants négatifs : pas de collision avec ceux de la session.
            self._insert(replace(event, id=-index))

    def _build(self) -> None:
        self.toasts = Adw.ToastOverlay()
        self.content = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title=t("Détail")))
        self.content.add_top_bar(header)
        if warning := system().warning:
            self.content.add_top_bar(Adw.Banner(title=warning, revealed=True))
        self._welcome()
        self.split = Adw.NavigationSplitView(
            sidebar=Adw.NavigationPage(title="Michel", child=self._sidebar()),
            content=Adw.NavigationPage(title=t("Détail"), child=self.content),
            min_sidebar_width=300,
        )
        self.toasts.set_child(self.split)
        self.set_content(self.toasts)

    def _welcome(self) -> None:
        """Accueil, tant que rien n'est affiché."""
        page = Adw.StatusPage(
            icon_name="security-high-symbolic",
            title=t("Que veux-tu vérifier ?"),
            description=t("Colle une commande, ouvre un fichier ou dépose-le ici."),
        )
        if not self._brain.configured:
            button = Gtk.Button(
                label=t("Configurer l'IA"),
                tooltip_text=t(AI_NEEDS),
                halign=Gtk.Align.CENTER,
                css_classes=["pill"],
            )
            button.connect("clicked", lambda _: self.get_application().set_up_ai())
            page.set_child(button)
        self.content.set_content(page)

    def settings_changed(self) -> None:
        if self._current is None:
            self._welcome()

    def rebuild(self) -> None:
        """Réécrit tout dans la langue choisie, sans perdre la session."""
        tab = self.tabs.get_visible_child_name()
        current, events = self._current, self.events
        collapsed = self.split.get_collapsed()
        self.events = []
        self._build()
        self.split.set_collapsed(collapsed)
        for event in reversed(events):
            self._insert(event)
        self.tabs.set_visible_child_name(tab)
        if current:
            self._show(*current)

    def _sidebar(self) -> Gtk.Widget:
        self.entry = Gtk.Entry(
            placeholder_text=t("Commande à vérifier"),
            secondary_icon_name="system-search-symbolic",
            margin_start=12,
            margin_end=12,
            margin_top=6,
            margin_bottom=6,
        )
        self.entry.connect("activate", self._on_command)
        self.entry.connect("icon-press", self._on_command)

        self.listbox = Gtk.ListBox()
        self.listbox.add_css_class("navigation-sidebar")
        self.listbox.connect("row-selected", self._on_selected)
        self.listbox.connect(
            "row-activated", lambda *_: self.split.set_show_content(True)
        )

        header = Adw.HeaderBar()
        header.pack_start(
            Gtk.Button(
                icon_name="go-previous-symbolic",
                tooltip_text=t("Revenir à la barre"),
                action_name="app.back",
            )
        )
        for symbol, tip, callback in (
            ("document-open-symbolic", t("Vérifier un fichier"), self._on_open),
            ("edit-paste-symbolic", t("Vérifier le presse-papier"), self._on_clipboard),
            (
                "camera-photo-symbolic",
                t("Capturer l'écran pour l'analyser"),
                lambda _button: self.get_application().capture(),
            ),
        ):
            button = Gtk.Button(icon_name=symbol, tooltip_text=tip)
            button.connect("clicked", callback)
            header.pack_start(button)
        header.pack_end(
            Gtk.Button(
                icon_name="emblem-system-symbolic",
                tooltip_text=t("Réglages"),
                action_name="app.settings",
            )
        )
        checks = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        checks.append(self.entry)
        checks.append(Gtk.ScrolledWindow(child=self.listbox, vexpand=True))
        self.processes = ProcessView(
            self._background,
            _icon,
            self._on_process,
            lambda: self.split.set_show_content(True),
        )
        self.tabs = Adw.ViewStack()
        self.tabs.add_titled_with_icon(
            checks, "checks", t("Vérifier"), "security-high-symbolic"
        )
        self.tabs.add_titled_with_icon(
            self.processes, "processes", t("Processus"), "view-list-symbolic"
        )
        self.tabs.connect("notify::visible-child-name", self._on_tab)
        switcher = Adw.ViewSwitcher(
            stack=self.tabs,
            policy=Adw.ViewSwitcherPolicy.WIDE,
            margin_start=12,
            margin_end=12,
            margin_bottom=6,
        )
        view = Adw.ToolbarView(content=self.tabs)
        view.add_top_bar(header)
        view.add_top_bar(switcher)
        return view

    def _on_tab(self, *_args) -> None:
        if self.tabs.get_visible_child_name() == "processes":
            self.processes.refresh()
        else:
            self._on_selected(None, self.listbox.get_selected_row())

    def show_checks(self) -> None:
        self.tabs.set_visible_child_name("checks")

    def show_processes(self, process: Process | None = None) -> None:
        self.tabs.set_visible_child_name("processes")
        if process:
            self.processes.open(process)
            self.split.set_show_content(True)

    # Analyse

    def _on_command(self, *_args) -> None:
        text = self.entry.get_text().strip()
        if text:
            self.entry.set_text("")
            self._background(lambda: self._brain.command(text), self.add)

    def _on_open(self, _button) -> None:
        def done(dialog, result):
            try:
                self._scan(dialog.open_finish(result))
            except GLib.Error:
                pass  # sélection annulée

        Gtk.FileDialog(title=t("Fichier à vérifier")).open(self, None, done)

    def _on_drop(self, _target, files, _x, _y) -> bool:
        for file in files.get_files():
            self._scan(file)
        return True

    def _scan(self, file: Gio.File) -> None:
        if not file.get_path():
            self.toast(t("Seuls les fichiers locaux peuvent être vérifiés."))
            return
        self._background(lambda: self._brain.file(Path(file.get_path())), self.add)

    def _on_clipboard(self, _button) -> None:
        if only_image(self.get_clipboard()):
            # Une image se montre dans la barre.
            self.get_application().check_clipboard()
            return

        def done(clipboard, result):
            try:
                text = clipboard.read_text_finish(result)
            except GLib.Error:
                text = None
            if text:
                self._background(lambda: self._brain.clipboard(text), self.add)
            else:
                self.toast(t("Le presse-papier ne contient pas de texte."))

        self.get_clipboard().read_text_async(None, done)

    def _background(self, work, done) -> None:
        def target():
            try:
                value = work()
            except (OSError, ValueError, ActionError, LLMError, Unsupported) as error:
                reason = system().why(error) if isinstance(error, OSError) else error
                GLib.idle_add(self.toast, t("Échec : {error}", error=reason))
            else:
                GLib.idle_add(done, value)

        threading.Thread(target=target, daemon=True).start()

    def record(self, event: Event, result: str, answer: str) -> None:
        if result:
            self.results[event.id] = result
        if answer:
            self.answers[event.id] = answer
        if self._current and self._current[0].id == event.id:
            self._show(*self._current)

    # Actions

    def _wait_consent(self, dialog: Adw.AlertDialog) -> None:
        self.get_application().hush()
        dialog.present(self)
        self.dialog = dialog

    @property
    def asking(self) -> bool:
        """Un accord est attendu dans cette fenêtre."""
        return self.dialog is not None and self.dialog.get_mapped()

    def request(self, action: Action) -> None:
        """Demande l'accord de l'utilisateur, sauf s'il l'a déjà donné."""
        if self.gate.allowed(action):
            journal.consent(
                action.label, "yes", "session", **journal.about(action.event)
            )
            self._execute(action)
            return
        dialog = Adw.AlertDialog(
            heading=t("{action} ?", action=action.label),
            body=t("Michel attend ton accord. Voici exactement ce qui est concerné :"),
        )
        target = _label(action.event.subject, "monospace", "card", "subject")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.append(
            Gtk.ScrolledWindow(
                child=target, propagate_natural_height=True, max_content_height=200
            )
        )
        check = None
        if action.risky:
            box.append(_label(t("Attention : {risk}.", risk=action.warning), "error"))
            check = Gtk.CheckButton(label=t("J'ai compris le risque"))
        elif action.name in REMEMBERABLE:
            check = Gtk.CheckButton(label=t("Ne plus demander pendant cette session"))
        if check:
            box.append(check)
        traced = journal.ready()
        if not traced:
            box.append(_label(t(NO_TRACE, why=journal.problem()), "error"))
        dialog.set_extra_child(box)

        dialog.add_response("refuse", t("Refuser"))
        dialog.add_response("allow", t("Autoriser"))
        dialog.set_default_response("refuse")
        dialog.set_close_response("closed")
        if action.risky and check:
            dialog.set_response_appearance("allow", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.set_response_enabled("allow", False)
            check.connect(
                "toggled",
                lambda c: dialog.set_response_enabled("allow", c.get_active()),
            )

        def answered(_dialog, response):
            remember = bool(check and not action.risky and check.get_active())
            answer = {"allow": "yes", "refuse": "no"}.get(response, "closed")
            facts = {**journal.about(action.event), "action": action.name}
            if answer == "yes":
                facts["for_session"] = remember
            journal.consent(dialog.get_heading(), answer, "click", **facts)
            if response == "allow":
                self.gate.grant(action, remember, untraced=not traced)
                self._execute(action)

        dialog.connect("response", answered)
        self._wait_consent(dialog)

    def _execute(self, action: Action) -> None:
        def done(outcome):
            message, event = outcome
            self.results[event.id] = message
            self.events = [event if e.id == event.id else e for e in self.events]
            if self._current and self._current[0].id == event.id:
                self._show(event, self._current[1])
            if action.name == "kill":
                if message == t("Processus arrêté."):
                    self.stopped.add(event.id)
                self.processes.refresh_soon()
            self.toast(message.splitlines()[0])

        if action.name == "clear-clipboard":  # GTK : fil principal uniquement

            def compare(clipboard, result):
                try:
                    current = clipboard.read_text_finish(result)
                except GLib.Error:
                    current = None
                if current != action.event.subject:
                    self.toast(
                        t("Le presse-papier a changé depuis : rien n'est effacé.")
                    )
                    return
                try:
                    done(self.gate.execute(action))
                except ActionError as error:
                    self.toast(t("Échec : {error}", error=error))

            self.get_clipboard().read_text_async(None, compare)
            return
        if action.name == "run":
            self.toast(t("Commande en cours…"))
        self._background(lambda: self.gate.execute(action), done)

    def ask_ai(self, event: Event, process: Process | None = None) -> None:
        """Montre exactement ce qui partirait, et attend l'accord."""
        try:
            inquiry = self._brain.inquiry(event, facts(process) if process else None)
        except LLMError as error:
            self.toast(t("Échec : {error}", error=error))
            return
        dialog = Adw.AlertDialog(
            heading=t("Demander à l'IA ?"),
            body=t(AI_SENDS, service=self._brain.service),
        )
        text = _label(clean(inquiry.text), "monospace", "card", "subject")
        dialog.set_extra_child(
            Gtk.ScrolledWindow(
                child=text, min_content_height=190, max_content_height=260
            )
        )
        dialog.add_response("refuse", t("Annuler"))
        dialog.add_response("send", t("Envoyer"))
        dialog.set_default_response("refuse")
        dialog.set_close_response("closed")

        def advised(new: Event) -> None:
            if process:
                self.processes.advise(process, new)
            else:
                self.update(new)

        def answered(_dialog, response):
            answer = {"send": "yes", "refuse": "no"}.get(response, "closed")
            facts = journal.about(event) | {"service": self._brain.service}
            journal.consent(dialog.get_heading(), answer, "click", **facts)
            if response == "send":
                self.toast(t("L'IA réfléchit…"))
                self._background(lambda: self._brain.opinion(event, inquiry), advised)

        dialog.connect("response", answered)
        self._wait_consent(dialog)

    def _investigate(self, event: Event, process: Process | None) -> None:
        """L'enquête est une conversation : elle se passe dans la barre."""
        done = partial(self.processes.advise, process) if process else self.update
        known = facts(process) if process else None
        self.get_application().investigate(event, known, done)

    def _discuss(self, event: Event, process: Process | None) -> None:
        known = facts(process) if process else None
        self.get_application().discuss(event, known)

    def _clear_clipboard(self, _text: str) -> None:
        self.get_clipboard().set("")

    # Affichage

    def add(self, event: Event) -> None:
        self.keep(event)
        self.tabs.set_visible_child_name("checks")
        ids = [known.id for known in self.events]
        row = self.listbox.get_row_at_index(ids.index(event.id))
        self.listbox.select_row(row)
        self.split.set_show_content(True)

    def keep(self, event: Event) -> None:
        """Ajoute à l'historique, sans rien afficher."""
        if all(known.id != event.id for known in self.events):
            self._insert(event)

    def update(self, event: Event) -> None:
        """Remplace un élément de l'historique par sa version avec avis."""
        ids = [known.id for known in self.events]
        if event.id not in ids:
            return
        index = ids.index(event.id)
        shown = self._current and self._current[0].id == event.id
        self.listbox.remove(self.listbox.get_row_at_index(index))
        del self.events[index]
        self._insert(event, index)
        if shown:
            self.listbox.select_row(self.listbox.get_row_at_index(index))

    def _insert(self, event: Event, index: int = 0) -> None:
        self.events.insert(index, event)
        row = _row(
            " ".join(event.subject[:300].split()),
            subtitle=f"{t(event.kind)} · {event.time} · {event.trust}/100",
            title_lines=1,
        )
        row.add_prefix(_icon(event, 16))
        self.listbox.insert(row, index)

    def toast(self, text: str) -> None:
        self.toasts.dismiss_all()
        toast = Adw.Toast(use_markup=False)
        toast.set_title(clean(text))
        self.toasts.add_toast(toast)

    def _on_selected(self, _listbox, row) -> None:
        if row is not None:
            self._show(self.events[row.get_index()])

    def _on_process(self, process: Process) -> None:
        if self.tabs.get_visible_child_name() == "processes":
            self._show(process.event, process)

    def _show(self, event: Event, process: Process | None = None) -> None:
        self._current = (event, process)
        result = self.results.get(event.id, "")
        if process and event.id in self.stopped:
            event = replace(event, pid=0)  # plus rien à arrêter
        info = details(process) if process else ()
        question = self.questions.get(event.id, "")
        answer = self.answers.get(event.id, "")
        extra = []
        if self._brain.ready and is_image(event):
            look = partial(self.get_application().look, Path(event.subject))
            extra.append((t("Montrer l'image à l'IA…"), look))
        if self._brain.can_advise(event):
            extra.append((t("Demander à l'IA…"), partial(self.ask_ai, event, process)))
        if self._brain.ready:
            deep = partial(self._investigate, event, process)
            if event.kind != "image":
                extra.append((t("Analyse approfondie…"), deep))
            talk = partial(self._discuss, event, process)
            extra.append((t("En discuter…"), talk))
        self.content.set_content(
            _detail(event, result, self.request, info, question, answer, extra)
        )


class Michel(Adw.Application):
    """Un seul processus : relancer la commande parle à celui qui tourne déjà."""

    def __init__(
        self,
        application_id: str = APP_ID,
        data_dir: Path | None = None,
        keyring=None,
    ):
        super().__init__(
            application_id=application_id,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        set_language(settings.load().language)
        self.data_dir = data_dir or _data_dir()
        keyring = keyring or system().keyring()
        self._keys = Keys(keyring)
        self.journal = journal.start(self.data_dir / "journal", settings.load)
        self.journal.on_problem = lambda why: GLib.idle_add(self._untraced, why)
        self.usage = Usage(self.data_dir / "usage.json")
        self._brain = Brain(self._keys.get, record=self.usage.record)
        self._voice = Voice(self._keys.get, self.usage.record)
        self._speech = Speech(self._keys.get, self.usage.record)
        self.chats = Chats(self.data_dir / "chats")
        self._window: Window | None = None
        self._bar: Bar | None = None
        self._resident = False
        self._resume: Chat | None = None  # à rouvrir après un changement de langue
        here = system()
        self._copy_alerts, self._process_alerts = here.alerts(), here.alerts()
        self._file_alerts = here.alerts()
        self._download_watch = DownloadWatch(self._downloaded)
        self._watch = ClipboardWatch(self._copied)
        self._process_watch = ProcessWatch(self._spotted)
        self._return = False  # fermer les réglages ramène à la barre
        self._alerted = False  # une alerte attend peut-être un clic
        self._reopening = 0  # ouverture prévue par `do_activate`
        self._shot = 0  # numéro de la dernière capture demandée
        self._covered = False  # la fenêtre est cachée le temps d'une capture

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        provider = Gtk.CssProvider()
        provider.load_from_string(_CSS + BAR_CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        for name, callback in (
            ("bar", self.toggle_bar),
            ("clipboard", self.check_clipboard),
            ("back", self.back_to_bar),
            ("settings", self.open_settings),
            ("quit", self.quit),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, run=callback: run())
            self.add_action(action)
        try:
            # Au prochain tour : une fenêtre ne s'ouvre pas pendant l'appel du système.
            system().listen(
                {
                    "bar": lambda: GLib.idle_add(self.toggle_bar),
                    "clipboard": lambda: GLib.idle_add(self.check_clipboard),
                }
            )
        except OSError as error:
            print(error, file=sys.stderr)  # Michel reste utilisable sans raccourci
        journal.write("app", "started")
        former = self.journal.former
        if former and former != __version__:
            journal.write("app", "updated", before=former)
        self._apply_watch()

    def _untraced(self, why: str) -> None:
        self._warn(t("Le journal ne peut pas s'écrire : {why}.", why=why))

    def do_shutdown(self) -> None:
        journal.write("app", "stopped")
        self.hush()
        Adw.Application.do_shutdown(self)

    def hush(self) -> None:
        """Coupe le micro et oublie ce qui a été dit."""
        if self._bar:
            self._bar.dictation.cancel()

    @property
    def asking(self) -> bool:
        return self._window is not None and self._window.asking

    def do_command_line(self, command_line) -> int:
        arguments = command_line.get_arguments()[1:]
        if "--background" in arguments:
            self.stay()
        elif "--clipboard" in arguments:
            self.check_clipboard()
        elif "--bar" in arguments:
            self.toggle_bar()
        else:
            self.open_window()
        return 0

    def do_activate(self) -> None:
        """Clic sur l'icône du Dock.

        macOS le dit aussi avant un clic sur une alerte, qui ouvre déjà ce qu'il faut :
        s'il y en a une, on lui laisse le temps d'arriver.
        """
        if self._reopening:
            GLib.source_remove(self._reopening)
        wait = 2000 if self._alerted else 0
        self._reopening = GLib.timeout_add(wait, self._reopen)

    def _reopen(self) -> bool:
        self._reopening = 0
        if not any(window.get_visible() for window in self.get_windows()):
            self.open_window()
        return GLib.SOURCE_REMOVE

    def _apply_watch(self) -> str:
        """Suit les réglages. Renvoie ce qui empêche une surveillance, ou « »."""
        current = settings.load()
        problem = ""
        if not current.watch_processes:
            self._process_watch.stop()
        elif missing := self._process_watch.start():
            problem = t("Processus : {error}", error=missing)
        if not current.watch_downloads:
            self._download_watch.stop()
        elif not self._download_watch.start():
            problem = t("Le dossier Téléchargements est introuvable.")
        self._watch.offer = current.clipboard == "offer"
        if current.clipboard == "off":
            self._watch.stop()
        elif not self._watch.start():
            problem = t("Ce bureau ne permet pas de surveiller les copies.")
        watching = (self._process_watch, self._download_watch, self._watch)
        if any(watch.active for watch in watching):
            system().prepare_alerts(lambda text: GLib.idle_add(self._warn, text))
            if not system().notifies:
                problem = t("Alertes : {error}", error=system().missing)
        return problem

    def _warn(self, text: str) -> None:
        print(text, file=sys.stderr)
        if self._window:
            self._window.toast(text)

    def _send(self, alerts, alert: Alert, event: Event, show) -> None:
        """`show` ouvre ce qu'il faut. Le clic peut arriver d'un autre fil."""

        def opened(token: str) -> None:
            self._alerted = False
            if self._reopening:
                GLib.source_remove(self._reopening)
                self._reopening = 0
            journal.write("alert", "opened", **facts)
            show(token)

        self._alerted = True
        facts = journal.about(event)
        journal.write("alert", "shown", security=True, **facts)
        try:
            alerts.send(alert, lambda token: GLib.idle_add(opened, token))
        except (OSError, GLib.Error) as error:
            print(error, file=sys.stderr)  # l'alerte ne doit rien arrêter

    def _copied(self, event: Event) -> None:
        def show(token: str) -> None:
            bar = self._get_bar()
            if token:
                bar.set_startup_id(token)
            bar.back()
            bar.alert(event)

        self._send(self._copy_alerts, clipboard_message(event), event, show)

    def _downloaded(self, event: Event) -> None:
        def show(token: str) -> None:
            window = self._get_window()
            if token:
                window.set_startup_id(token)
            self.open_checks(event)

        self._send(self._file_alerts, file_message(event), event, show)

    def _spotted(self, found: list[Process]) -> None:
        def show(token: str) -> None:
            window = self._get_window()
            if token:
                window.set_startup_id(token)
            self.open_processes(found[0])

        self._send(self._process_alerts, process_message(found), found[0].event, show)

    def stay(self) -> None:
        """Reste en arrière-plan, sans fenêtre."""
        if not self._resident:
            self._resident = True
            self.hold()

    def toggle_bar(self) -> None:
        self._get_bar().toggle()

    def check_clipboard(self) -> None:
        bar = self._get_bar()
        if not bar.is_active():
            bar.set_visible(False)  # rouverte, elle passe devant
        bar.back()
        bar.check_clipboard()

    def back_to_bar(self) -> None:
        bar = self._get_bar()
        if self._window:
            self._window.set_visible(False)
        bar.back()

    def _get_bar(self) -> Bar:
        self.stay()
        if self._bar is None:
            self._bar = Bar(self, self._brain, self._voice, self._speech)
            if self._resume:
                self._bar.open_chat(self._resume)
                self._resume = None
        return self._bar

    def _get_window(self) -> Window:
        if self._window is None:
            self._window = Window(self, self._brain, self.data_dir)
            self._window.connect("close-request", self._on_window_closed)
        return self._window

    def investigate(self, event: Event, known, done) -> None:
        self.back_to_bar()
        self._bar.investigate(event, known, done)

    def look(self, path: Path) -> None:
        self.back_to_bar()
        self._bar.look(path)

    def capture(self) -> None:
        """Ouvre l'outil de capture du système, sans les fenêtres de Michel."""
        bar = self._get_bar()
        if bar.busy:
            return
        try:
            tool = system().capture()
        except Unsupported as error:
            bar.back()
            bar.captured(b"", error=str(error))
            return
        self._shot += 1
        turn = self._shot
        if self._window and self._window.get_visible():
            self._covered = True
            self._window.set_visible(False)
        bar.set_visible(False)

        def done(data: bytes, kept: str, error: str) -> None:
            if turn != self._shot:
                return  # une autre capture a été demandée depuis
            if self._covered:
                self._covered = False
                self._window.set_visible(True)
            bar.back()
            bar.captured(data, kept, error)

        # Le temps que les fenêtres disparaissent de l'écran.
        GLib.timeout_add(300, lambda: tool.take(done))

    def discuss(self, event: Event, known) -> None:
        self.back_to_bar()
        self._bar.discuss(event, known)

    def update(self, event: Event) -> None:
        if self._window:
            self._window.update(event)

    def open_window(self, event: Event | None = None, action=None) -> None:
        self._get_window().present()
        if event:
            self._window.add(event)
        if action:
            self._window.request(action)

    # Commandes autorisées dans la barre. L'autorisation reste celle de la fenêtre.

    def grant(self, action: Action, question: str = "", untraced=False) -> None:
        """À n'appeler qu'en réponse à un accord explicite de l'utilisateur."""
        window = self._get_window()
        window.keep(action.event)
        if question:
            window.questions[action.event.id] = question
        window.gate.grant(action, untraced=untraced)

    def execute(self, action: Action) -> str:
        return self._get_window().gate.execute(action)[0]

    def record(self, event: Event, result: str = "", answer: str = "") -> None:
        """Garde dans l'historique de la fenêtre ce que la barre a montré."""
        self._get_window().record(event, result, answer)

    def open_checks(self, event: Event | None = None, action=None) -> None:
        self.open_window(event, action)
        self._window.show_checks()

    def open_processes(self, process: Process | None = None) -> None:
        self.open_window()
        self._window.show_processes(process)

    def open_settings(self, page: str = "", from_bar: bool = False) -> None:
        """Ouverts depuis la barre, les réglages y ramènent quand on les ferme."""
        alone = not (self._window and self._window.get_visible())
        self.open_window()
        self._return = from_bar and alone
        self._show_settings(page)

    def set_up_ai(self) -> None:
        self.open_settings("ai")

    def _show_settings(self, page: str = "") -> None:
        self.preferences = Preferences(
            self._brain,
            self._voice,
            self._speech,
            self._keys,
            self.usage,
            self.journal,
            self.data_dir,
            self.change_language,
        )
        if page and page != "ai":
            self.preferences.set_visible_page_name(page)
        self.preferences.connect("closed", self._on_settings_closed)
        self.preferences.present(self._window)
        if page == "ai":
            self.preferences.ask_key()

    def _on_settings_closed(self, dialog: Preferences) -> None:
        if dialog.replaced:
            return
        if self._window:
            self._window.settings_changed()
        if self._bar:
            self._bar.show_icon()
            self._bar.dictation.refresh()
        try:
            if launcher := system().launcher:
                launcher.set_icon(icon.file(settings.load().icon, self.data_dir))
        except (OSError, ValueError) as error:
            if self._window:
                self._window.toast(t("Échec : {error}", error=error))
        problem = self._apply_watch()
        if problem and self._window:
            self._window.toast(problem)
        if self._return:
            self._return = False
            self.back_to_bar()

    def change_language(self) -> None:
        """Applique aussitôt la langue enregistrée dans les réglages."""
        set_language(settings.load().language)
        if self._bar:
            self._resume = self._bar.chat
            self.hush()
            self._bar.destroy()  # refaite à la prochaine ouverture
            self._bar = None
        if self._window:
            self._window.rebuild()
            self.preferences.replaced = True
            self.preferences.force_close()
            self._show_settings()

    def _on_window_closed(self, window) -> bool:
        if self._resident:  # garde l'historique de la session
            window.set_visible(False)
            return True
        self._window = None
        return False


def main() -> int:
    show = sys.excepthook

    def crashed(kind, error, trace) -> None:
        journal.crashed(kind, error, trace)
        show(kind, error, trace)

    def lost(args) -> None:
        if args.exc_value:
            crashed(args.exc_type, args.exc_value, args.exc_traceback)

    sys.excepthook, threading.excepthook = crashed, lost
    return Michel().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
