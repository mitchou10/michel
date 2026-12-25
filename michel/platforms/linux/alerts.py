"""Alertes par les notifications du bureau."""

import html
from collections.abc import Callable

from gi.repository import Gio, GLib

from michel.models import Alert

_SERVICE = "org.freedesktop.Notifications"
_PATH = "/org/freedesktop/Notifications"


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
