"""Page « Journal » des réglages : lire, chercher, vérifier et exporter."""

import threading
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from michel import journal_view as view  # noqa: E402
from michel.i18n import N, number, t  # noqa: E402
from michel.journal import Content, Journal, Report  # noqa: E402
from michel.render import clean  # noqa: E402

_STEP = 50  # entrées montrées d'un coup
_WAIT = 300  # ms sans rien taper avant de chercher
_PERIODS = (
    (N("Depuis le début"), 0),
    (N("Aujourd'hui"), 1),
    (N("7 derniers jours"), 7),
    (N("30 derniers jours"), 30),
)


def _row(title: str, subtitle: str = "", **properties) -> Adw.ActionRow:
    row = Adw.ActionRow(use_markup=False, **properties)
    row.set_title(clean(title))
    row.set_subtitle(clean(subtitle))
    return row


def _list() -> Gtk.ListBox:
    return Gtk.ListBox(
        selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"]
    )


class JournalPage(Adw.PreferencesPage):
    def __init__(
        self,
        log: Journal,
        toast: Callable[[str], None],
        push: Callable[[Adw.NavigationPage], None],
    ):
        super().__init__(
            title=t("Journal"),
            name="journal",
            icon_name="text-x-generic-symbolic",
        )
        self._log, self._toast, self._push = log, toast, push
        self._turn = 0  # une recherche plus récente remplace les précédentes
        self._timer = 0
        self._limit = _STEP
        self._reading = False  # le détail d'une entrée cache la liste
        self.dialog: Adw.AlertDialog | None = None  # dernière demande d'export

        state = Adw.PreferencesGroup()
        self.add(state)
        self.state = _row(t("Vérification du journal"))
        self.mark = Gtk.Image(icon_name="security-medium-symbolic")
        self.state.add_prefix(self.mark)
        self.check_button = Gtk.Button(label=t("Vérifier"), valign=Gtk.Align.CENTER)
        self.check_button.connect("clicked", lambda _button: self.check())
        self.state.add_suffix(self.check_button)
        state.add(self.state)

        filters = Adw.PreferencesGroup()
        self.add(filters)
        self.shown = Adw.ComboRow(
            title=t("Montrer"),
            model=Gtk.StringList.new([t(name) for name in view.SHOWN.values()]),
        )
        self.period = Adw.ComboRow(
            title=t("Période"),
            model=Gtk.StringList.new([t(name) for name, _ in _PERIODS]),
        )
        self.search = Gtk.SearchEntry(
            placeholder_text=t("Chercher un mot, un fichier, une adresse"),
            margin_top=12,
        )
        for row in (self.shown, self.period):
            row.connect("notify::selected", lambda *_: self.refresh())
            filters.add(row)
        self.search.connect("changed", self._on_typed)
        filters.add(self.search)

        self.entries = Adw.PreferencesGroup(title=t("Entrées"))
        self.add(self.entries)
        self.export_button = Gtk.Button(
            label=t("Exporter…"), valign=Gtk.Align.CENTER, css_classes=["flat"]
        )
        self.export_button.connect("clicked", self._on_export)
        self.entries.set_header_suffix(self.export_button)
        self._box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.entries.add(self._box)
        self.more = Gtk.Button(
            label=t("Voir plus"),
            halign=Gtk.Align.CENTER,
            css_classes=["pill"],
            visible=False,
        )
        self.more.connect("clicked", self._on_more)
        self.connect("map", self._on_shown)
        self.connect("unmap", lambda *_: self._forget_timer())

    def _on_shown(self, *_args) -> None:
        if self._reading:  # retour d'un détail : la liste garde sa place
            self._reading = False
            return
        self.refresh()
        self.check()

    def _background(self, work, done, failed=None) -> None:
        def target() -> None:
            try:
                result = work()
            except (OSError, ValueError) as error:
                text = t("Échec : {error}", error=error)
                GLib.idle_add(failed or self._toast, text)
            else:
                GLib.idle_add(done, result)

        threading.Thread(target=target, daemon=True).start()

    # Vérifier

    def check(self) -> None:
        self.check_button.set_sensitive(False)
        self.state.set_subtitle(t("En cours…"))
        self._background(self._log.check, self._checked, self._unchecked)

    def _mark(self, style: str, icon: str) -> None:
        self.mark.set_from_icon_name(icon)
        self.mark.set_css_classes([style])

    def _checked(self, report: Report) -> None:
        self.check_button.set_sensitive(True)
        if not report.problems:
            self._mark("success", "emblem-ok-symbolic")
            count = number(report.entries)
            self.state.set_subtitle(t("Journal intact : {n} entrées.", n=count))
            return
        self._mark("error", "dialog-error-symbolic")
        first = report.problems[0]
        self.state.set_subtitle(
            t(
                "Attention, {n} anomalie(s). La première : {file}, ligne {line}.",
                n=number(len(report.problems)),
                file=clean(first.file),
                line=first.line,
            )
        )

    def _unchecked(self, text: str) -> None:
        self.check_button.set_sensitive(True)
        self._mark("error", "dialog-error-symbolic")
        self.state.set_subtitle(clean(text))

    # Chercher

    @property
    def first(self) -> date | None:
        """Premier jour de la période choisie."""
        days = _PERIODS[self.period.get_selected()][1]
        return date.today() - timedelta(days=days - 1) if days else None

    def _forget_timer(self) -> None:
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def _on_typed(self, _entry) -> None:
        self._forget_timer()

        def ready() -> bool:
            self._timer = 0
            self.refresh()
            return GLib.SOURCE_REMOVE

        self._timer = GLib.timeout_add(_WAIT, ready)

    def _on_more(self, _button) -> None:
        self.refresh(self._limit + _STEP)

    def refresh(self, limit: int = _STEP) -> None:
        self._turn += 1
        turn, self._limit = self._turn, limit
        shown = list(view.SHOWN)[self.shown.get_selected()]
        wanted = view.wanted(shown, self.search.get_text())
        first = self.first

        def show(found: tuple[list[dict], bool]) -> None:
            if turn == self._turn:
                self._show(*found)

        def failed(text: str) -> None:
            if turn == self._turn:
                self._show([], False, text)

        self._background(lambda: self._log.search(wanted, limit, first), show, failed)

    def _show(self, found: list[dict], more: bool, problem: str = "") -> None:
        while child := self._box.get_first_child():
            self._box.remove(child)
        if not found:
            empty = _list()
            empty.append(_row(problem or t("Rien à montrer ici.")))
            self._box.append(empty)
        day, rows = None, _list()
        for entry in found:
            if view.day(entry) != day:
                day, rows = view.day(entry), _list()
                self._box.append(
                    Gtk.Label(label=day, xalign=0, css_classes=["heading"])
                )
                self._box.append(rows)
            rows.append(self._entry(entry))
        self.more.set_visible(more)
        self._box.append(self.more)

    def _entry(self, entry: dict, link: bool = True) -> Adw.ActionRow:
        row = _row(
            view.title(entry), view.summary(entry), subtitle_lines=2, activatable=link
        )
        if entry.get("security") is True:
            row.add_prefix(
                Gtk.Image(
                    icon_name="dialog-warning-symbolic",
                    tooltip_text=t("Mérite un regard"),
                    css_classes=["warning"],
                )
            )
        when = view.moment(entry)
        if when:
            row.add_suffix(
                Gtk.Label(
                    label=f"{when:%H:%M:%S}", css_classes=["numeric", "dim-label"]
                )
            )
        if link:
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.connect("activated", lambda _row: self.open(entry))
        return row

    # Une entrée, et ce qui s'est passé autour

    def open(self, entry: dict) -> None:
        page = Adw.PreferencesPage()
        story = Adw.PreferencesGroup(
            title=t("Toute l'histoire"),
            description=t("Ce qui concerne le même élément, dans l'ordre."),
            visible=False,
        )
        page.add(story)
        about = Adw.PreferencesGroup(title=t("Détails"))
        page.add(about)
        for name, value in view.facts(entry):
            about.add(
                _row(
                    name,
                    value,
                    subtitle_lines=0,
                    subtitle_selectable=True,
                    css_classes=["property"],
                )
            )

        def show(found: list[dict]) -> None:
            if len(found) < 2:
                return  # l'entrée elle-même, seule
            for other in found:
                row = self._entry(other, link=False)
                if other == entry:
                    row.add_suffix(Gtk.Image(icon_name="object-select-symbolic"))
                story.add(row)
            story.set_visible(True)

        shell = Adw.ToolbarView(content=page)
        shell.add_top_bar(Adw.HeaderBar())
        self._reading = True
        self._push(Adw.NavigationPage(title=view.title(entry), child=shell))
        self._background(lambda: self._log.story(entry), show)

    # Exporter

    def _on_export(self, _button) -> None:
        first = self.first
        self.export_button.set_sensitive(False)

        def failed(text: str) -> None:
            self.export_button.set_sensitive(True)
            self._toast(text)

        def ready(content: Content) -> None:
            self.export_button.set_sensitive(True)
            if content.entries:
                self._confirm(content, first)
            else:
                self._toast(t("Rien à exporter sur cette période."))

        self._background(lambda: self._log.content(first), ready, failed)

    def _confirm(self, content: Content, first: date | None) -> None:
        lines = [
            t("Période : {period}", period=t(_PERIODS[self.period.get_selected()][0])),
            t("{n} entrées, sans tenir compte du filtre :", n=number(content.entries)),
        ]
        for kind, count in sorted(content.types.items()):
            name = t(view.SHOWN.get(kind, N("Illisibles ou inconnues")))
            lines.append(f"• {name} : {number(count)}")
        text = [
            "\n".join(lines),
            t(
                "On y voit tes commandes, des noms de fichiers et des adresses. Les "
                "secrets reconnus sont masqués, mais ce filtre peut en manquer : relis "
                "le fichier avant de le partager."
            ),
        ]
        if content.detailed:
            text.append(
                t(
                    "Attention : il contient aussi des textes privés, gardés par le "
                    "mode détaillé."
                )
            )
        dialog = Adw.AlertDialog(
            heading=t("Exporter le journal ?"), body="\n\n".join(text)
        )
        dialog.add_response("keep", t("Annuler"))
        dialog.add_response("export", t("Choisir où l'enregistrer…"))
        dialog.set_default_response("keep")
        dialog.set_close_response("keep")

        def answered(_dialog, response: str) -> None:
            if response == "export":
                self._choose(first)

        dialog.connect("response", answered)
        dialog.present(self)
        self.dialog = dialog

    def _choose(self, first: date | None) -> None:
        def done(chooser, result) -> None:
            try:
                file = chooser.save_finish(result)
            except GLib.Error:
                return  # choix annulé
            if path := file.get_path():
                self.export(Path(path), first)
            else:
                self._toast(t("Choisis un dossier de ta machine."))

        name = f"michel-journal-{date.today().isoformat()}.jsonl"
        chooser = Gtk.FileDialog(title=t("Exporter le journal"), initial_name=name)
        chooser.save(self.get_root(), None, done)

    def export(self, path: Path, first: date | None) -> None:
        """À n'appeler qu'après un accord."""

        def done(count: int) -> None:
            self._toast(t("{n} entrées exportées.", n=number(count)))
            self.refresh(self._limit)

        self._background(lambda: self._log.export(path, first), done)
