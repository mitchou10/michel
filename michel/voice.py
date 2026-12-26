"""Transforme une voix en texte, par un service compatible OpenAI choisi à part.

Le son ne peut pas être masqué comme un texte : rien ne part tant que la reconnaissance
vocale est coupée. Le texte reçu n'est pas fiable, et ne lance jamais rien.
"""

import array
import io
import math
import secrets
import sys
import wave
from collections.abc import Callable
from dataclasses import replace
from urllib.parse import urlsplit

from michel import elevenlabs, i18n, settings
from michel.catalog import Model, hears, read_models
from michel.i18n import t
from michel.llm import Recorder
from michel.platforms.base import AI_KEY, SOUND_RATE, VOICE_KEY
from michel.render import clean
from michel.service import MAX_RESPONSE, ServiceError, reach, read_object
from michel.settings import Settings

MAX_TEXT = 4000  # une minute de parole en fait environ 1000
_SILENCE = 100  # sur 32 768 : un micro coupé ne donne presque que des zéros
AUTO = "auto"
# Écrites dans leur propre langue, comme dans le choix de la langue de Michel.
LANGUAGES = {
    "fr": "Français",
    "en": "English",
    "de": "Deutsch",
    "es": "Español",
    "it": "Italiano",
    "nl": "Nederlands",
    "pl": "Polski",
    "pt": "Português",
    "tr": "Türkçe",
    "ru": "Русский",
    "uk": "Українська",
    "ar": "العربية",
    "hi": "हिन्दी",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
}


def spoken(config: Settings) -> str:
    """Code de la langue parlée. Vide : au service de la reconnaître."""
    if config.voice_language:
        return "" if config.voice_language == AUTO else config.voice_language
    known = config.language in i18n.available()
    return (config.language if known else i18n.system_language())[:2]


def _form(fields: dict[str, str], sound: bytes) -> tuple[bytes, str]:
    """Le formulaire attendu, et son type avec la limite entre les champs."""
    limit = secrets.token_hex(16)
    parts = [
        f'--{limit}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
        f"{value}\r\n".encode()
        for name, value in fields.items()
        if value
    ]
    parts.append(
        f"--{limit}\r\nContent-Disposition: form-data; "
        f'name="file"; filename="voix.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
    )
    parts += [sound, f"\r\n--{limit}--\r\n".encode()]
    return b"".join(parts), f"multipart/form-data; boundary={limit}"


def _tidy(text: str) -> str:
    """Une seule ligne, sans caractère invisible, et pas trop longue."""
    line = clean(" ".join(text.split()))
    return line if len(line) <= MAX_TEXT else f"{line[:MAX_TEXT]}…"


def heard(sound: bytes) -> bool:
    """Le micro a-t-il capté quelque chose ? `sound` est sans en-tête."""
    points = _points(sound)
    return bool(points) and max(max(points), -min(points)) > _SILENCE


def _points(sound: bytes) -> array.array:
    points = array.array("h", sound[: len(sound) // 2 * 2])
    if sys.byteorder == "big":
        points.byteswap()
    return points


def beep() -> bytes:
    """Une seconde de son fabriqué, qui ne contient rien de privé."""
    return b"".join(
        round(6000 * math.sin(2 * math.pi * 440 * n / SOUND_RATE)).to_bytes(
            2, "little", signed=True
        )
        for n in range(SOUND_RATE)
    )


def wav(data: bytes) -> bytes:
    """Ajoute l'en-tête WAV, en mémoire."""
    output = io.BytesIO()
    with wave.open(output, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(SOUND_RATE)
        sound.writeframes(data)
    return output.getvalue()


def _address(config: Settings) -> str:
    return config.base_url if config.voice_same else config.voice_url


class Voice:
    def __init__(
        self,
        get_key: Callable[[str, Settings], str],
        record: Recorder,
        load: Callable[[], Settings] = settings.load,
        save: Callable[[Settings], None] = settings.save,
    ):
        self._get_key = get_key  # reçoit l'usage et les réglages
        self._record = record
        self._load = load
        self._save = save

    @property
    def enabled(self) -> bool:
        return self._load().voice_enabled

    @property
    def address(self) -> str:
        """Adresse qui reçoit le son."""
        return _address(self._load())

    @property
    def agreed(self) -> bool:
        """L'utilisateur accepte-t-il d'envoyer sa voix à cette adresse ?"""
        config = self._load()
        return bool(config.voice_agreed) and config.voice_agreed == _address(config)

    def agree(self, address: str) -> None:
        """À n'appeler qu'après un oui, avec l'adresse que l'utilisateur a vue."""
        self._save(replace(self._load(), voice_agreed=address))

    def transcribe(self, sound: bytes) -> str:
        """Le texte reconnu dans `sound`, au format WAV. Bloque : hors du fil GTK."""
        # Relu ici : le service a pu changer pendant l'écoute.
        config = self._load()
        if config.voice_agreed != _address(config):
            raise ServiceError(t("tu n'as pas encore accepté d'envoyer ta voix ici"))
        return self._send(config, sound)

    def _send(self, config: Settings, sound: bytes) -> str:
        if not config.voice_enabled:
            raise ServiceError(t("la reconnaissance vocale est coupée"))
        address, key = _address(config), self._key(config)
        fields = {
            "model": config.voice_model,
            "language": spoken(config),
        }
        path, own = "audio/transcriptions", None
        if elevenlabs.at(address):
            path, own = "speech-to-text", elevenlabs.headers(key)
            fields = {
                "model_id": config.voice_model or elevenlabs.LISTENING,
                "language_code": spoken(config),
            }
        body, kind = _form(fields, sound)
        with reach(address, key, path, body, kind, 120, own) as response:
            data = read_object(response.read(MAX_RESPONSE))
        text = data.get("text")
        if not isinstance(text, str):
            raise ServiceError(t("service incompatible (réponse inattendue)"))
        name = config.voice_model or urlsplit(address).hostname or "?"
        try:
            # Le prix réglé est celui de l'IA, pas celui de ce service.
            self._record(name, data.get("usage"), None)
        except OSError:
            pass  # un compteur illisible ne doit pas faire perdre le texte
        return _tidy(text)

    def _key(self, config: Settings) -> str:
        """La clé de l'IA ne part que vers l'adresse de l'IA."""
        return self._get_key(AI_KEY if config.voice_same else VOICE_KEY, config)

    def models(self) -> list[Model]:
        """Modèles du service qui savent reconnaître une voix. N'envoie aucun son."""
        config = self._load()
        if elevenlabs.at(_address(config)):
            return [Model(elevenlabs.LISTENING)]
        models = []
        try:
            with reach(_address(config), self._key(config), "models") as response:
                models = read_models(read_object(response.read(MAX_RESPONSE)), hears)
        except ServiceError as error:
            if error.status != 404:  # whisper.cpp n'a pas de liste
                raise
        if not models:
            raise ServiceError(t("ce service n'annonce aucun modèle, écris son nom"))
        return models

    def test(self) -> None:
        self._send(self._load(), wav(beep()))
