"""Clés des services. Chacune ne part que vers le serveur pour lequel on l'a donnée.

Peut bloquer : à appeler hors du fil GTK.
"""

from urllib.parse import urlsplit

from michel import journal
from michel.i18n import t
from michel.platforms.base import AI_KEY, VOICE_KEY
from michel.settings import Settings


def origin(address: str) -> str:
    """Le serveur d'une adresse, sans son chemin. Vide si elle est inutilisable."""
    try:
        url = urlsplit(address.strip())
        port = url.port or {"https": 443, "http": 80}.get(url.scheme)
    except ValueError:
        return ""
    if not url.hostname or not port:
        return ""
    return f"{url.scheme}://{url.hostname}:{port}"


class Keys:
    def __init__(self, keyring):
        self._keyring = keyring

    @staticmethod
    def _places(role: str, config: Settings) -> list[str]:
        """Noms où chercher la clé, la plus récente d'abord."""
        if role == AI_KEY:
            address, former = config.base_url, config.old_key_for
        elif role == VOICE_KEY:
            address, former = config.voice_url, config.old_voice_key_for
        else:
            address, former = config.speech_url, ""
        server = origin(address)
        if not server:
            return []
        # Avant, il y avait une seule clé par usage, sans le nom de son serveur.
        return [f"{role}@{server}", *([role] if origin(former) == server else [])]

    def get(self, role: str, config: Settings) -> str:
        for name in self._places(role, config):
            if key := self._keyring.get(name):
                return key
        return ""

    def store(self, role: str, config: Settings, key: str) -> None:
        places = self._places(role, config)
        if not places:
            raise ValueError(t("choisis d'abord l'adresse du service"))
        self._keyring.store(key, places[0])
        journal.write("settings", "key-added", place=places[0])

    def delete(self, role: str, config: Settings) -> None:
        for name in self._places(role, config):
            self._keyring.delete(name)
            journal.write("settings", "key-deleted", place=name)
