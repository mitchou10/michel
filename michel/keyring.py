"""Clé API dans le trousseau GNOME. Peut bloquer : à appeler hors du fil GTK."""

import gi

gi.require_version("Secret", "1")
from gi.repository import GLib, Secret  # noqa: E402

from michel.i18n import t  # noqa: E402

_SCHEMA = Secret.Schema.new(
    "io.github.mitchou10.Michel",
    Secret.SchemaFlags.NONE,
    {"name": Secret.SchemaAttributeType.STRING},
)
_NAME = {"name": "api-key"}


class KeyringError(Exception):
    pass


def _call(function, *args):
    try:
        return function(_SCHEMA, _NAME, *args, None)
    except GLib.Error as error:
        reason = t("trousseau inaccessible : {error}", error=error.message)
        raise KeyringError(reason) from error


def get() -> str:
    return _call(Secret.password_lookup_sync) or ""


def store(key: str) -> None:
    _call(
        Secret.password_store_sync,
        Secret.COLLECTION_DEFAULT,
        "Clé API de Michel",
        key,
    )


def delete() -> None:
    _call(Secret.password_clear_sync)
