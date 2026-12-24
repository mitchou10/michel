"""Liste des processus dans la fenêtre. Lue à l'ouverture et à la demande."""

from dataclasses import replace

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from michel import activity, processes  # noqa: E402
from michel.i18n import number, t  # noqa: E402
from michel.models import Event  # noqa: E402
from michel.processes import Process  # noqa: E402
from michel.render import clean  # noqa: E402


def size(octets: int) -> str:
    megabytes = octets / 1024**2
    if megabytes >= 1024:
        return t("{n} Go", n=number(megabytes / 1024, 1))
    return t("{n} Mo", n=number(megabytes))


def details(process: Process) -> list[tuple[str, str]]:
    return [
        (t("Numéro (PID)"), str(process.pid)),
        (t("Utilisateur"), process.user),
        (t("Programme"), process.program or t("illisible sans droits administrateur")),
        (t("Lancé par"), process.parent),
        (t("Mémoire"), size(process.memory)),
        (t("Processeur, en moyenne"), t("{n} %", n=number(process.cpu, 1))),
        *activity.details(process.activity),
    ]


def facts(process: Process) -> list[tuple[str, str]]:
    """Ce qui aide à juger le programme, sans ce qui t'identifie."""
    return [
        (t("Programme"), process.program or t("illisible sans droits administrateur")),
        (t("Lancé par"), process.parent),
        *activity.details(process.activity),
    ]


class ProcessView(Gtk.Box):
    def __init__(self, background, make_icon, on_selected, on_activated):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._background = background
        self._make_icon = make_icon
        self._on_selected = on_selected
        self._loading = False
        self.shown: list[Process] = []
        self._opinions: dict[tuple[int, str], Event] = {}
        self._wanted: Process | None = None  # à montrer après la lecture

        self.search = Gtk.SearchEntry(placeholder_text=t("Filtrer"), hexpand=True)
        self.search.connect(
            "search-changed", lambda *_: self.listbox.invalidate_filter()
        )
        refresh = Gtk.Button(
            icon_name="view-refresh-symbolic", tooltip_text=t("Actualiser la liste")
        )
        refresh.connect("clicked", lambda *_: self.refresh())
        bar = Gtk.Box(spacing=6, margin_start=12, margin_end=12, margin_bottom=6)
        bar.append(self.search)
        bar.append(refresh)
        self.summary = Gtk.Label(
            xalign=0, margin_start=14, css_classes=["dim-label", "caption"]
        )

        self.listbox = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.listbox.set_filter_func(self._matches)
        self.listbox.connect("row-selected", self._selected)
        self.listbox.connect("row-activated", lambda *_: on_activated())
        self.append(bar)
        self.append(self.summary)
        self.append(Gtk.ScrolledWindow(child=self.listbox, vexpand=True))

    def open(self, process: Process) -> None:
        """Relit la liste et y choisit ce processus."""
        self.search.set_text("")
        self._wanted = process
        self.refresh()

    def refresh(self) -> None:
        if not self._loading:
            self._loading = True
            self._background(self._scan, self._show)

    def _scan(self) -> list[Process]:
        try:
            return processes.scan()
        finally:
            self._loading = False

    def advise(self, process: Process, event: Event) -> None:
        """Garde l'avis de l'IA, même quand la liste est relue."""
        self._opinions[process.pid, event.started] = event
        self._show(self.shown)

    def _with_opinion(self, process: Process) -> Process:
        event = process.event
        known = self._opinions.get((process.pid, event.started))
        # Un avis donné sur d'autres signes ne vaut plus.
        if known is None or event.spent or known.reasons != event.reasons:
            return process
        return replace(process, event=replace(known, id=event.id, pid=event.pid))

    def _show(self, found: list[Process]) -> None:
        found = [self._with_opinion(process) for process in found]
        found.sort(key=lambda p: p.event.trust)  # l'ordre d'origine départage
        selected = self.listbox.get_selected_row()
        previous = self.shown[selected.get_index()] if selected else None
        wanted, self._wanted = self._wanted, None
        previous = wanted or previous
        listed = False
        focus = self.get_root().get_focus() if self.get_root() else None
        inside = focus is not None and focus.is_ancestor(self.listbox)
        if inside:  # sinon GTK choisirait un autre processus à la place
            self.search.grab_focus()
        self.listbox.remove_all()
        self.shown = found
        for process in found:
            row = Adw.ActionRow(use_markup=False, title_lines=1, subtitle_lines=1)
            row.set_title(clean(process.name))
            trust, memory = process.event.trust, size(process.memory)
            row.set_subtitle(clean(f"{trust}/100 · {memory} · {process.user}"))
            row.add_prefix(self._make_icon(process.event, 16))
            self.listbox.append(row)
            same = previous and (process.pid, process.event.started) == (
                previous.pid,
                previous.event.started,
            )
            if same:
                listed = True
                self.listbox.select_row(row)
                if wanted or inside:
                    row.grab_focus()  # la liste défile jusqu'à lui
        if wanted and not listed:  # déjà terminé : plus rien à arrêter
            self._on_selected(replace(wanted, event=replace(wanted.event, pid=0)))
        levels = [p.event.level for p in found]
        self.summary.set_label(
            t(
                "{n} processus : {watch} à regarder, {unknown} d'origine inconnue",
                n=len(found),
                watch=levels.count("douteux") + levels.count("dangereux"),
                unknown=levels.count("inconnu"),
            )
        )

    def _matches(self, row: Gtk.ListBoxRow) -> bool:
        text = self.search.get_text().casefold()
        process = self.shown[row.get_index()]
        fields = (process.name, process.event.subject, process.user, str(process.pid))
        return any(text in field.casefold() for field in fields)

    def _selected(self, _listbox, row) -> None:
        if row is not None:
            self._on_selected(self.shown[row.get_index()])

    def refresh_soon(self) -> None:
        GLib.timeout_add(300, lambda: self.refresh() or False)
