"""Surveille copies, processus et téléchargements, et alerte si c'est suspect.

Tout reste sur la machine : seules les règles locales servent, et rien n'est gardé.
"""

import html
import os
import stat
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib  # noqa: E402

from michel.analysis import clipboard_alert, file_alert  # noqa: E402
from michel.i18n import t  # noqa: E402
from michel.models import Event  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.platforms.base import Unsupported  # noqa: E402
from michel.processes import Process, Sentry  # noqa: E402
from michel.render import clean  # noqa: E402

_SERVICE = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"


class ClipboardWatch:
    """Sous Wayland, seule la fenêtre active peut lire le presse-papier. GNOME le
    partage aussi avec les programmes X11, sans cette limite : on passe par là.
    """

    def __init__(self, on_alert: Callable[[Event], None]):
        self._on_alert = on_alert
        self._clipboard: Gdk.Clipboard | None = None
        self._handler = 0
        # Une empreinte, pas le texte : c'est parfois un mot de passe.
        self._last: int | None = None
        self.offer = False  # proposer aussi ce qui n'est pas suspect

    @property
    def active(self) -> bool:
        return self._handler != 0

    def start(self) -> bool:
        """False si ce bureau ne le permet pas."""
        if self.active:
            return True
        if self._clipboard is None:
            name = os.environ.get("DISPLAY")
            display = Gdk.Display.open(name) if name else None
            if display is None:
                return False
            self._clipboard = display.get_clipboard()
        self._handler = self._clipboard.connect("changed", self._changed)
        self._changed(self._clipboard)
        return True

    def stop(self) -> None:
        if self._clipboard and self.active:
            self._clipboard.disconnect(self._handler)
        self._handler = 0
        self._last = None

    def _changed(self, clipboard: Gdk.Clipboard) -> None:
        names = clipboard.get_formats().get_mime_types() or []
        if any(name.startswith("text/plain") for name in names):
            clipboard.read_text_async(None, self._read)

    def _read(self, clipboard: Gdk.Clipboard, result: Gio.AsyncResult) -> None:
        try:
            text = clipboard.read_text_finish(result)
        except GLib.Error:
            return  # déjà remplacé
        if not self.active or not text or hash(text) == self._last:
            return
        self._last = hash(text)

        def work() -> None:
            if event := clipboard_alert(text, self.offer):
                GLib.idle_add(self._alert, event)

        threading.Thread(target=work, daemon=True).start()

    def _alert(self, event: Event) -> None:
        # Remplacé ou surveillance coupée entre-temps : plus rien à signaler.
        if self.active and hash(event.subject) == self._last:
            self._on_alert(event)


class ProcessWatch:
    """Regarde souvent les nouveaux processus, et de temps en temps tous les autres."""

    PERIOD = 5  # secondes
    FULL = 12  # un passage sur 12 relit tout

    def __init__(self, on_alert: Callable[[list[Process]], None]):
        self._on_alert = on_alert
        self._timer = 0
        self._turn = 0
        self._busy = False
        self._sentry = Sentry()

    @property
    def active(self) -> bool:
        return self._timer != 0

    def start(self) -> str:
        """Renvoie ce qui empêche la surveillance, ou « »."""
        if not self.active:
            try:
                system().pids()
            except Unsupported as error:
                return str(error)
            self._sentry, self._turn = Sentry(), 0
            self._timer = GLib.timeout_add_seconds(self.PERIOD, self._tick)
            self._tick()
        return ""

    def stop(self) -> None:
        if self.active:
            GLib.source_remove(self._timer)
        self._timer = 0

    def _tick(self) -> bool:
        if not self._busy:
            self._busy = True
            everything = self._turn % self.FULL == 0
            self._turn += 1
            threading.Thread(
                target=self._work, args=(self._sentry, everything), daemon=True
            ).start()
        return GLib.SOURCE_CONTINUE

    def _work(self, sentry: Sentry, everything: bool) -> None:
        try:
            if found := sentry.check(everything):
                GLib.idle_add(self._alert, found)
        except OSError:
            pass  # /proc a changé pendant la lecture : au prochain passage
        finally:
            self._busy = False

    def _alert(self, found: list[Process]) -> None:
        if self.active:
            self._on_alert(found)


class DownloadWatch:
    """Prévenu par le système à chaque nouveau fichier : aucun coût au repos."""

    DELAY = 1500  # ms sans changement avant de lire le fichier
    _UNFINISHED = {".part", ".crdownload", ".tmp", ".download", ".partial"}
    _READY = {
        Gio.FileMonitorEvent.CREATED,
        Gio.FileMonitorEvent.CHANGED,
        Gio.FileMonitorEvent.CHANGES_DONE_HINT,
        Gio.FileMonitorEvent.MOVED_IN,
        Gio.FileMonitorEvent.RENAMED,
    }

    def __init__(self, on_alert: Callable[[Event], None]):
        self._on_alert = on_alert
        self._monitor: Gio.FileMonitor | None = None
        self._waiting: dict[Path, int] = {}
        self._checked: dict[Path, tuple[int, int]] = {}

    @property
    def active(self) -> bool:
        return self._monitor is not None

    @staticmethod
    def folder() -> str | None:
        return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)

    def start(self) -> bool:
        """False si le dossier des téléchargements est introuvable."""
        if self.active:
            return True
        folder = self.folder()
        if not folder or not os.path.isdir(folder):
            return False
        try:
            self._monitor = Gio.File.new_for_path(folder).monitor_directory(
                Gio.FileMonitorFlags.WATCH_MOVES
            )
        except GLib.Error:
            return False
        self._monitor.connect("changed", self._changed)
        return True

    def stop(self) -> None:
        if self._monitor:
            self._monitor.cancel()
        for timer in self._waiting.values():
            GLib.source_remove(timer)
        self._monitor = None
        self._waiting, self._checked = {}, {}

    def _changed(self, _monitor, file, other, kind) -> None:
        # Un navigateur écrit « x.part », puis lui donne son vrai nom.
        name = (other if kind == Gio.FileMonitorEvent.RENAMED else file).get_path()
        if kind not in self._READY or not name or not self.active:
            return
        path = Path(name)
        if path.suffix.lower() in self._UNFINISHED or path.name.startswith("."):
            return
        if timer := self._waiting.pop(path, 0):
            GLib.source_remove(timer)
        self._waiting[path] = GLib.timeout_add(self.DELAY, self._settled, path)

    def _settled(self, path: Path) -> bool:
        self._waiting.pop(path, None)
        try:
            info = path.lstat()
        except OSError:
            return GLib.SOURCE_REMOVE  # déjà reparti
        mark = (info.st_mtime_ns, info.st_size)
        # Vide : le navigateur réserve le nom pendant le téléchargement.
        ready = stat.S_ISREG(info.st_mode) and info.st_size
        if ready and self._checked.get(path) != mark:
            self._checked[path] = mark
            threading.Thread(target=self._work, args=(path,), daemon=True).start()
        return GLib.SOURCE_REMOVE

    def _work(self, path: Path) -> None:
        try:
            if event := file_alert(path):
                GLib.idle_add(self._alert, event)
        except (OSError, ValueError):
            pass  # déplacé ou supprimé pendant la lecture

    def _alert(self, event: Event) -> None:
        if self.active:
            self._on_alert(event)


@dataclass(frozen=True)
class Alert:
    title: str
    body: str
    action: str
    dangerous: bool


def clipboard_message(event: Event) -> Alert:
    dangerous = event.level == "dangereux"
    # Le contenu copié n'est pas montré : l'écran peut être verrouillé ou partagé.
    if dangerous or event.level == "douteux":
        title = t("Ce que tu viens de copier est {level}", level=t(event.level))
        body = f"{_reasons(event)}\n{t('Ne le colle pas sans vérifier.')}"
    else:
        title = t("Analyser avec Michel ?")
        body = t("Tu viens de copier une commande ou un lien.")
    return Alert(title, body, t("Analyser"), dangerous)


def file_message(event: Event) -> Alert:
    name = clean(Path(event.subject).name)
    title = t("Téléchargement {level} : {name}", level=t(event.level), name=name)
    advice = t("Ne l'ouvre pas sans vérifier.")
    body = f"{_reasons(event)}\n{advice}"
    return Alert(title, body, t("Voir"), event.level == "dangereux")


def process_message(found: list[Process]) -> Alert:
    dangerous = any(process.event.level == "dangereux" for process in found)
    if len(found) == 1:
        event, name = found[0].event, clean(found[0].name)
        title = t("Processus {level} : {name}", level=t(event.level), name=name)
        return Alert(title, _reasons(event), t("Voir"), dangerous)
    names = ", ".join(clean(process.name) for process in found[:5])
    title = t("{n} processus à vérifier", n=len(found))
    return Alert(title, names, t("Voir"), dangerous)


def _reasons(event: Event) -> str:
    return " · ".join(t(reason) for reason in event.reasons[:2])


class Alerts:
    """Notifications du bureau. La nouvelle remplace la précédente."""

    def __init__(self) -> None:
        self._bus: Gio.DBusConnection | None = None
        self._id = 0
        self._open: Callable[[str], None] | None = None
        self._token = ""

    def send(self, alert: Alert, on_open: Callable[[str], None]) -> None:
        """`on_open` reçoit de quoi faire passer une fenêtre devant."""
        if self._bus is None:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            self._bus.signal_subscribe(
                _SERVICE,
                _SERVICE,
                None,
                _PATH,
                None,
                Gio.DBusSignalFlags.NONE,
                self._signal,
            )
        actions = ["default", alert.action, "open", alert.action]
        hints = {
            "urgency": GLib.Variant("y", 2 if alert.dangerous else 1),
            "transient": GLib.Variant("b", not alert.dangerous),
        }
        self._open = on_open
        self._bus.call(
            _SERVICE,
            _PATH,
            _SERVICE,
            "Notify",
            GLib.Variant(
                "(susssasa{sv}i)",
                (
                    "Michel",
                    self._id,
                    "security-medium",
                    alert.title,
                    html.escape(alert.body),
                    actions,
                    hints,
                    -1,
                ),
            ),
            GLib.VariantType("(u)"),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
            self._sent,
        )

    def _sent(self, bus: Gio.DBusConnection, result: Gio.AsyncResult) -> None:
        try:
            self._id = bus.call_finish(result).unpack()[0]
        except GLib.Error:
            self._id = 0  # aucun service de notification

    def _signal(self, _bus, _sender, _path, _interface, name, values) -> None:
        number, *rest = values.unpack()
        if not self._id or number != self._id:
            return
        if name == "ActivationToken":
            self._token = rest[0]  # permet à la barre de passer devant
        elif name == "ActionInvoked" and self._open:
            self._open(self._token)
        elif name == "NotificationClosed":
            self._id, self._open, self._token = 0, None, ""
