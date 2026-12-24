"""Capture d'écran par le portail du bureau : l'utilisateur choisit ce qu'il montre."""

import os
import secrets
import tempfile
from collections.abc import Callable
from pathlib import Path

from gi.repository import Gio, GLib

from michel.i18n import t

_SERVICE = "org.freedesktop.portal.Desktop"
_PATH = "/org/freedesktop/portal/desktop"
_REQUEST = "org.freedesktop.portal.Request"
MAX_BYTES = 50_000_000

# Reçoit l'image, l'endroit où le système l'a gardée, et l'erreur. Trois fois vide si
# l'utilisateur a annulé.
Done = Callable[[bytes, str, str], None]


def _temporary(path: Path) -> bool:
    folders = [tempfile.gettempdir(), os.environ.get("XDG_RUNTIME_DIR", "")]
    real = path.resolve()
    return any(real.is_relative_to(Path(f).resolve()) for f in folders if f)


def _collect(uri: str) -> tuple[bytes, str]:
    """Lit la capture. Un fichier temporaire est effacé, même après un échec ; celui
    que le système range dans les images de l'utilisateur est à lui : il reste.
    """
    name = Gio.File.new_for_uri(uri).get_path()
    if not name:
        raise OSError(t("capture introuvable"))
    path = Path(name)
    try:
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise OSError(t("image trop grande"))
    finally:
        if temporary := _temporary(path):
            path.unlink(missing_ok=True)
    return data, "" if temporary else str(path)


def take(done: Done) -> None:
    """Ouvre l'outil de capture du système. À n'appeler qu'à la demande."""
    token = f"michel{secrets.token_hex(8)}"
    subscription = 0

    def finish(data: bytes, kept: str, error: str) -> None:
        nonlocal subscription
        if subscription:
            bus.signal_unsubscribe(subscription)
            subscription = 0
            done(data, kept, error)

    def answered(_bus, _sender, _path, _interface, _signal, values) -> None:
        code, results = values.unpack()
        if code == 1:  # annulée
            finish(b"", "", "")
            return
        try:
            if code or not results.get("uri"):
                raise OSError(t("le système a refusé la capture"))
            data, kept = _collect(results["uri"])
        except OSError as error:
            finish(b"", "", error.strerror or str(error))
        else:
            finish(data, kept, "")

    def called(_bus, result) -> None:
        try:
            bus.call_finish(result)
        except GLib.Error as error:
            finish(b"", "", error.message)

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    except GLib.Error as error:
        done(b"", "", error.message)
        return
    sender = bus.get_unique_name().removeprefix(":").replace(".", "_")
    subscription = bus.signal_subscribe(
        _SERVICE,
        _REQUEST,
        "Response",
        f"{_PATH}/request/{sender}/{token}",
        None,
        Gio.DBusSignalFlags.NONE,
        answered,
    )
    options = {
        "handle_token": GLib.Variant("s", token),
        "interactive": GLib.Variant("b", True),
        "modal": GLib.Variant("b", False),
    }
    bus.call(
        _SERVICE,
        _PATH,
        "org.freedesktop.portal.Screenshot",
        "Screenshot",
        GLib.Variant("(sa{sv})", ("", options)),
        GLib.VariantType("(o)"),
        Gio.DBusCallFlags.NONE,
        -1,
        None,
        called,
    )
