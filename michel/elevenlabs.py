"""Le format d'ElevenLabs, pour parler et pour reconnaître une voix.

https://elevenlabs.io/docs/api-reference
"""

import json
from urllib.parse import quote

from michel.catalog import Model
from michel.i18n import t
from michel.service import (
    MAX_RESPONSE,
    MAX_SOUND,
    ServiceError,
    host,
    reach,
    read_object,
)

HOST = "api.elevenlabs.io"
LISTENING = "scribe_v2"  # le service ne dit pas lesquels savent écouter
_SPEEDS = (0.7, 1.2)


def at(address: str) -> bool:
    return host(address) == HOST


def headers(key: str) -> dict[str, str]:
    return {"xi-api-key": key} if key else {}


def sound(
    address: str, key: str, text: str, model: str, voice: str, speed: float
) -> bytes:
    slow, fast = _SPEEDS
    body: dict = {
        "text": text,
        "voice_settings": {"speed": max(slow, min(fast, speed))},
    }
    if model:
        body["model_id"] = model
    path = f"text-to-speech/{quote(voice, safe='')}?output_format=wav_24000"
    data = json.dumps(body).encode()
    with reach(address, key, path, data, seconds=120, own=headers(key)) as response:
        return response.read(MAX_SOUND)


def voices(address: str, key: str) -> list[Model]:
    place = address.rstrip("/").removesuffix("/v1")
    with reach(place, key, "v2/voices?page_size=100", own=headers(key)) as response:
        found = read_object(response.read(MAX_RESPONSE)).get("voices")
    return [
        Model(voice["voice_id"], str(voice.get("name") or ""))
        for voice in (found if isinstance(found, list) else [])
        if isinstance(voice, dict) and isinstance(voice.get("voice_id"), str)
    ]


def models(address: str, key: str) -> list[Model]:
    """Ceux qui savent parler."""
    with reach(address, key, "models", own=headers(key)) as response:
        try:
            found = json.loads(response.read(MAX_RESPONSE))
        except ValueError:
            found = None
    if not isinstance(found, list):
        raise ServiceError(t("service incompatible (réponse inattendue)"))
    return [
        Model(model["model_id"], str(model.get("name") or ""))
        for model in found
        if isinstance(model, dict) and isinstance(model.get("model_id"), str)
        if model.get("can_do_text_to_speech")
    ]
