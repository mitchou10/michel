"""Fenêtre de bureau (GTK4 / libadwaita).

Les textes analysés sont hostiles : ils passent par `clean` et ne sont jamais
interprétés comme du balisage.
"""

import os
import sys
import threading
from dataclasses import replace
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from michel import keyring as system_keyring  # noqa: E402
from michel.actions import (  # noqa: E402
    REMEMBERABLE,
    Action,
    ActionError,
    Gate,
    actions_for,
)
from michel.bar import CSS as BAR_CSS  # noqa: E402
from michel.bar import Bar  # noqa: E402
from michel.llm import Brain  # noqa: E402
from michel.models import Event  # noqa: E402
from michel.preferences import Preferences  # noqa: E402
from michel.process_view import ProcessView, details  # noqa: E402
from michel.processes import Process  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.usage import Usage  # noqa: E402

APP_ID = "io.github.mitchou10.Michel"
_STYLE = {
    "probablement légitime": ("success", "emblem-ok-symbolic"),
    "douteux": ("warning", "dialog-warning-symbolic"),
    "dangereux": ("error", "dialog-error-symbolic"),
}

_CSS = """
.subject, .chart { padding: 12px; }
levelbar.success block.filled { background-color: @success_color; }
levelbar.warning block.filled { background-color: @warning_color; }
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


def _detail(event: Event, result: str, on_action, info=()) -> Gtk.Widget:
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
    titles.append(_label(event.level.capitalize(), "title-1", style))
    titles.append(_label(f"{event.kind} · {event.time}", "dim-label"))
    header.append(titles)
    page.append(header)

    gauge = Gtk.LevelBar(min_value=0, max_value=100, value=event.trust)
    for offset in ("low", "high", "full"):
        gauge.remove_offset_value(offset)  # couleur unie, quel que soit le score
    gauge.add_css_class(style)
    gauge.set_hexpand(True)
    score = Gtk.Box(spacing=12)
    score.append(gauge)
    score.append(_label(f"{event.trust}/100", "numeric"))
    page.append(_group("Niveau de confiance", score))

    subject = _label(event.subject, "monospace", "card", "subject", selectable=True)
    page.append(_group("Commande lancée" if info else "Contenu analysé", subject))

    if event.reasons:
        reasons = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        reasons.add_css_class("boxed-list")
        for reason in event.reasons:
            row = _row(reason, title_lines=0)
            reasons.append(row)
        page.append(_group("Pourquoi", reasons))

    if info:
        facts = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        facts.add_css_class("boxed-list")
        for name, value in info:
            row = _row(name, subtitle_lines=0, subtitle_selectable=True)
            row.set_subtitle(clean(value))
            row.add_css_class("property")
            facts.append(row)
        page.append(_group("Informations", facts))

    if event.opinion:
        page.append(_group("Avis de l'IA", _label(event.opinion)))

    if event.advice:
        page.append(_group("Conseil", _label(event.advice)))

    buttons = Gtk.Box(spacing=12)
    for action in actions_for(event):
        button = Gtk.Button(label=f"{action.label}…")
        button.add_css_class("pill")
        button.connect("clicked", lambda _button, a=action: on_action(a))
        buttons.append(button)
    page.append(buttons)

    if result:
        output = _label(result, "monospace", "card", "subject", selectable=True)
        page.append(_group("Résultat", output))

    clamp = Adw.Clamp(child=page, maximum_size=640)
    return Gtk.ScrolledWindow(child=clamp, hscrollbar_policy=Gtk.PolicyType.NEVER)


def _data_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(base) / "michel"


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
        self._current: tuple[Event, Process | None] | None = None

        self.toasts = Adw.ToastOverlay()
        self.content = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="Détail"))
        self.content.add_top_bar(header)
        self.content.set_content(
            Adw.StatusPage(
                icon_name="security-high-symbolic",
                title="Que veux-tu vérifier ?",
                description="Colle une commande, ouvre un fichier ou dépose-le ici.",
            )
        )
        self.split = Adw.NavigationSplitView(
            sidebar=Adw.NavigationPage(title="Michel", child=self._sidebar()),
            content=Adw.NavigationPage(title="Détail", child=self.content),
            min_sidebar_width=300,
        )
        self.toasts.set_child(self.split)
        self.set_content(self.toasts)

        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 640sp"))
        narrow.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(narrow)
        self.set_size_request(360, 400)

        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self._on_drop)
        self.add_controller(drop)

        for index, event in enumerate(self.gate.quarantined(), 1):
            # Identifiants négatifs : pas de collision avec ceux de la session.
            self._insert(replace(event, id=-index))

    def _sidebar(self) -> Gtk.Widget:
        self.entry = Gtk.Entry(
            placeholder_text="Commande à vérifier",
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
                tooltip_text="Revenir à la barre",
                action_name="app.back",
            )
        )
        for icon, tip, callback in (
            ("document-open-symbolic", "Vérifier un fichier", self._on_open),
            ("edit-paste-symbolic", "Vérifier le presse-papier", self._on_clipboard),
        ):
            button = Gtk.Button(icon_name=icon, tooltip_text=tip)
            button.connect("clicked", callback)
            header.pack_start(button)
        header.pack_end(
            Gtk.Button(
                icon_name="emblem-system-symbolic",
                tooltip_text="Réglages",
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
            checks, "checks", "Vérifier", "security-high-symbolic"
        )
        self.tabs.add_titled_with_icon(
            self.processes, "processes", "Processus", "system-run-symbolic"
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

    def show_processes(self) -> None:
        self.tabs.set_visible_child_name("processes")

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

        Gtk.FileDialog(title="Fichier à vérifier").open(self, None, done)

    def _on_drop(self, _target, files, _x, _y) -> bool:
        for file in files.get_files():
            self._scan(file)
        return True

    def _scan(self, file: Gio.File) -> None:
        if not file.get_path():
            self.toast("Seuls les fichiers locaux peuvent être vérifiés.")
            return
        self._background(lambda: self._brain.file(Path(file.get_path())), self.add)

    def _on_clipboard(self, _button) -> None:
        def done(clipboard, result):
            try:
                text = clipboard.read_text_finish(result)
            except GLib.Error:
                text = None
            if text:
                self._background(lambda: self._brain.clipboard(text), self.add)
            else:
                self.toast("Le presse-papier ne contient pas de texte.")

        self.get_clipboard().read_text_async(None, done)

    def _background(self, work, done) -> None:
        def target():
            try:
                value = work()
            except (OSError, ValueError, ActionError) as error:
                GLib.idle_add(self.toast, f"Échec : {error}")
            else:
                GLib.idle_add(done, value)

        threading.Thread(target=target, daemon=True).start()

    # Actions

    def request(self, action: Action) -> None:
        """Demande l'accord de l'utilisateur, sauf s'il l'a déjà donné."""
        if self.gate.allowed(action):
            self._execute(action)
            return
        dialog = Adw.AlertDialog(
            heading=f"{action.label} ?",
            body="Michel attend ton accord. Voici exactement ce qui est concerné :",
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
            box.append(_label(f"Attention : {action.warning}.", "error"))
            check = Gtk.CheckButton(label="J'ai compris le risque")
        elif action.name in REMEMBERABLE:
            check = Gtk.CheckButton(label="Ne plus demander pendant cette session")
        if check:
            box.append(check)
        dialog.set_extra_child(box)

        dialog.add_response("refuse", "Refuser")
        dialog.add_response("allow", "Autoriser")
        dialog.set_default_response("refuse")
        dialog.set_close_response("refuse")
        if action.risky and check:
            dialog.set_response_appearance("allow", Adw.ResponseAppearance.DESTRUCTIVE)
            dialog.set_response_enabled("allow", False)
            check.connect(
                "toggled",
                lambda c: dialog.set_response_enabled("allow", c.get_active()),
            )

        def answered(_dialog, response):
            if response == "allow":
                remember = bool(check and not action.risky and check.get_active())
                self.gate.grant(action, remember)
                self._execute(action)

        dialog.connect("response", answered)
        dialog.present(self)
        self.dialog = dialog

    def _execute(self, action: Action) -> None:
        def done(outcome):
            message, event = outcome
            self.results[event.id] = message
            self.events = [event if e.id == event.id else e for e in self.events]
            if self._current and self._current[0].id == event.id:
                self._show(event, self._current[1])
            if action.name == "kill":
                self.processes.refresh_soon()
            self.toast(message.splitlines()[0])

        if action.name == "clear-clipboard":  # GTK : fil principal uniquement

            def compare(clipboard, result):
                try:
                    current = clipboard.read_text_finish(result)
                except GLib.Error:
                    current = None
                if current != action.event.subject:
                    self.toast("Le presse-papier a changé depuis : rien n'est effacé.")
                    return
                try:
                    done(self.gate.execute(action))
                except ActionError as error:
                    self.toast(f"Échec : {error}")

            self.get_clipboard().read_text_async(None, compare)
            return
        if action.name == "run":
            self.toast("Commande en cours…")
        self._background(lambda: self.gate.execute(action), done)

    def _clear_clipboard(self, _text: str) -> None:
        self.get_clipboard().set("")

    # Affichage

    def add(self, event: Event) -> None:
        self._insert(event)
        self.tabs.set_visible_child_name("checks")
        self.listbox.select_row(self.listbox.get_row_at_index(0))
        self.split.set_show_content(True)

    def _insert(self, event: Event) -> None:
        self.events.insert(0, event)
        row = _row(
            " ".join(event.subject[:300].split()),
            subtitle=f"{event.kind} · {event.time} · {event.trust}/100",
            title_lines=1,
        )
        row.add_prefix(_icon(event, 16))
        self.listbox.prepend(row)

    def toast(self, text: str) -> None:
        self.toasts.dismiss_all()
        toast = Adw.Toast(use_markup=False)
        toast.set_title(clean(text))
        self.toasts.add_toast(toast)

    def _on_selected(self, _listbox, row) -> None:
        if row is not None:
            self._show(self.events[row.get_index()])

    def _on_process(self, process: Process) -> None:
        self._show(process.event, process)

    def _show(self, event: Event, process: Process | None = None) -> None:
        self._current = (event, process)
        result = self.results.get(event.id, "")
        if process and result.startswith("Processus arrêté"):
            event = replace(event, pid=0)  # plus rien à arrêter
        info = details(process) if process else ()
        self.content.set_content(_detail(event, result, self.request, info))


class Michel(Adw.Application):
    """Un seul processus : relancer la commande parle à celui qui tourne déjà."""

    def __init__(
        self,
        application_id: str = APP_ID,
        data_dir: Path | None = None,
        keyring=system_keyring,
    ):
        super().__init__(
            application_id=application_id,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self._data_dir = data_dir or _data_dir()
        self._keyring = keyring
        self._usage = Usage(self._data_dir / "usage.json")
        self._brain = Brain(keyring.get, record=self._usage.record)
        self._window: Window | None = None
        self._bar: Bar | None = None
        self._resident = False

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
            ("back", self.back_to_bar),
            ("settings", self.open_settings),
            ("quit", self.quit),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, run=callback: run())
            self.add_action(action)

    def do_command_line(self, command_line) -> int:
        arguments = command_line.get_arguments()[1:]
        if "--background" in arguments:
            self.stay()
        elif "--bar" in arguments:
            self.toggle_bar()
        else:
            self.open_window()
        return 0

    def stay(self) -> None:
        """Reste en arrière-plan, sans fenêtre."""
        if not self._resident:
            self._resident = True
            self.hold()

    def toggle_bar(self) -> None:
        self._get_bar().toggle()

    def back_to_bar(self) -> None:
        bar = self._get_bar()
        if self._window:
            self._window.set_visible(False)
        bar.back()

    def _get_bar(self) -> Bar:
        self.stay()
        if self._bar is None:
            self._bar = Bar(
                self,
                self.open_window,
                self.open_settings,
                self.open_processes,
                self._brain,
            )
        return self._bar

    def open_window(self, event: Event | None = None, action=None) -> None:
        if self._window is None:
            self._window = Window(self, self._brain, self._data_dir)
            self._window.connect("close-request", self._on_window_closed)
        self._window.present()
        if event:
            self._window.add(event)
        if action:
            self._window.request(action)

    def open_processes(self) -> None:
        self.open_window()
        self._window.show_processes()

    def open_settings(self, page: str = "", from_bar: bool = False) -> None:
        """Ouverts depuis la barre, les réglages y ramènent quand on les ferme."""
        alone = not (self._window and self._window.get_visible())
        self.open_window()
        self.preferences = Preferences(
            self._brain, self._keyring, self._usage, self._data_dir
        )
        if page:
            self.preferences.set_visible_page_name(page)
        if from_bar and alone:
            self.preferences.connect("closed", lambda *_: self.back_to_bar())
        self.preferences.present(self._window)

    def _on_window_closed(self, window) -> bool:
        if self._resident:  # garde l'historique de la session
            window.set_visible(False)
            return True
        self._window = None
        return False


def main() -> int:
    return Michel().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
