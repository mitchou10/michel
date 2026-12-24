"""Surveille le presse-papier et alerte s'il devient suspect.

Tout reste sur la machine : seules les règles locales servent, et rien n'est gardé.
"""

import html
import os
import threading
from collections.abc import Callable

import gi

gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib  # noqa: E402

from michel.analysis import clipboard_alert  # noqa: E402
from michel.i18n import t  # noqa: E402
from michel.models import Event  # noqa: E402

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


class Alerts:
    """Notifications du bureau. La nouvelle remplace la précédente."""

    def __init__(self, on_open: Callable[[Event, str], None]):
        self._on_open = on_open
        self._bus: Gio.DBusConnection | None = None
        self._id = 0
        self._event: Event | None = None
        self._token = ""

    def send(self, event: Event) -> None:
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
        dangerous = event.level == "dangereux"
        # Le contenu copié n'est pas montré : l'écran peut être verrouillé ou partagé.
        if dangerous or event.level == "douteux":
            title = t("Ce que tu viens de copier est {level}", level=t(event.level))
            reasons = " · ".join(t(reason) for reason in event.reasons[:2])
            body = f"{reasons}\n{t('Ne le colle pas sans vérifier.')}"
        else:
            title = t("Analyser avec Michel ?")
            body = t("Tu viens de copier une commande ou un lien.")
        body = html.escape(body)
        actions = ["default", t("Analyser"), "open", t("Analyser")]
        hints = {
            "urgency": GLib.Variant("y", 2 if dangerous else 1),
            "transient": GLib.Variant("b", not dangerous),
        }
        self._event = event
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
                    title,
                    body,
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
        elif name == "ActionInvoked" and self._event:
            self._on_open(self._event, self._token)
        elif name == "NotificationClosed":
            self._id, self._event, self._token = 0, None, ""
