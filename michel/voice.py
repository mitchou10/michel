"""Transforme une voix en texte, par un service compatible OpenAI choisi à part.

Le son ne peut pas être masqué comme un texte : rien ne part tant que la reconnaissance
vocale est coupée. Le texte reçu n'est pas fiable, et ne lance jamais rien.
"""

import io
import math
import secrets
import struct
import wave
from collections.abc import Callable
from urllib.parse import urlsplit

from michel import i18n, settings
from michel.i18n import t
from michel.llm import Recorder
from michel.platforms.base import AI_KEY, VOICE_KEY
from michel.render import clean
from michel.service import MAX_RESPONSE, ServiceError, reach, read_object
from michel.settings import Settings

MAX_TEXT = 4000  # une minute de parole en fait environ 1000
RATE = 16_000  # ce qu'attendent ces modèles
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


def beep() -> bytes:
    """Une seconde de son fabriqué, qui ne contient rien de privé."""
    wave_points = (
        round(6000 * math.sin(2 * math.pi * 440 * n / RATE)) for n in range(RATE)
    )
    output = io.BytesIO()
    with wave.open(output, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        sound.writeframes(b"".join(struct.pack("<h", point) for point in wave_points))
    return output.getvalue()


class Voice:
    def __init__(
        self,
        get_key: Callable[[str], str],
        record: Recorder,
        load: Callable[[], Settings] = settings.load,
    ):
        self._get_key = get_key  # reçoit le nom de la clé
        self._record = record
        self._load = load

    def transcribe(self, sound: bytes) -> str:
        """Le texte reconnu dans `sound`, au format WAV. Bloque : hors du fil GTK."""
        config = self._load()
        if not config.voice_enabled:
            raise ServiceError(t("la reconnaissance vocale est coupée"))
        # La clé de l'IA ne part que vers l'adresse de l'IA.
        same = config.voice_same
        address = config.base_url if same else config.voice_url
        key = self._get_key(AI_KEY if same else VOICE_KEY)
        fields = {
            "model": config.voice_model,
            "language": spoken(config),
            "response_format": "json",
        }
        body, kind = _form(fields, sound)
        with reach(address, key, "audio/transcriptions", body, kind, 120) as response:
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

    def test(self) -> None:
        self.transcribe(beep())
