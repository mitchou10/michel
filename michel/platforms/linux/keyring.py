"""Clés des services dans le trousseau GNOME.

Peut bloquer : à appeler hors du fil GTK.
"""

import gi

gi.require_version("Secret", "1")
from gi.repository import GLib, Secret  # noqa: E402

from michel.i18n import t  # noqa: E402
from michel.platforms.base import AI_KEY, KEY_LABELS  # noqa: E402

_SCHEMA = Secret.Schema.new(
    "io.github.mitchou10.Michel",
    Secret.SchemaFlags.NONE,
    {"name": Secret.SchemaAttributeType.STRING},
)


class KeyringError(Exception):
    pass


def _call(function, name, *args):
    try:
        return function(_SCHEMA, {"name": name}, *args, None)
    except GLib.Error as error:
        reason = t("trousseau inaccessible : {error}", error=error.message)
        raise KeyringError(reason) from error


def get(name: str = AI_KEY) -> str:
    return _call(Secret.password_lookup_sync, name) or ""


def store(key: str, name: str = AI_KEY) -> None:
    _call(
        Secret.password_store_sync,
        name,
        Secret.COLLECTION_DEFAULT,
        KEY_LABELS[name],
        key,
    )


def delete(name: str = AI_KEY) -> None:
    _call(Secret.password_clear_sync, name)
