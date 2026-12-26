"""Le format d'Anthropic, traduit depuis et vers celui d'OpenAI que Michel utilise.

https://platform.claude.com/docs/en/api/messages
"""

import json
from collections.abc import Callable
from datetime import datetime
from urllib.parse import urlsplit

from michel.i18n import t
from michel.redact import redact
from michel.service import MAX_RESPONSE, ServiceError, reach, read_object

HOST = "api.anthropic.com"
_VERSION = "2026-10-21"
_LONGEST = 16_000  # tokens de la réponse, réflexion comprise ; le service l'exige


def speaks(address: str) -> bool:
    """Ce service attend-il ce format ?"""
    try:
        return urlsplit(address).hostname == HOST
    except ValueError:
        return False


def _headers(key: str) -> dict[str, str]:
    return {"anthropic-version": _VERSION, **({"x-api-key": key} if key else {})}


def _part(part: dict) -> dict:
    if part["type"] != "image_url":
        return part
    kind, _, data = part["image_url"]["url"].partition(";base64,")
    source = {
        "type": "base64",
        "media_type": kind.removeprefix("data:"),
        "data": data,
    }
    return {"type": "image", "source": source}


def _body(model: str, messages: list[dict]) -> dict:
    """Les consignes vont à part, et un message vide serait refusé."""
    orders = [m["content"] for m in messages if m["role"] == "system" and m["content"]]
    talk = []
    for message in messages:
        content = message["content"]
        if message["role"] == "system" or not content:
            continue
        if isinstance(content, list):
            content = [_part(part) for part in content]
        talk.append({"role": message["role"], "content": content})
    body = {"model": model, "max_tokens": _LONGEST, "messages": talk, "stream": True}
    return {**body, "system": "\n\n".join(orders)} if orders else body


def answer(
    address: str,
    key: str,
    model: str,
    messages: list[dict],
    on_text: Callable[[str], bool],
    seconds: int,
) -> tuple[str, dict, object]:
    """La réponse, les tokens comptés et le modèle exact.

    Toujours reçue par morceaux : une longue réflexion dépasserait le délai d'attente.
    """
    body = json.dumps(_body(model, messages)).encode()
    with reach(
        address, key, "messages", body, seconds=seconds, own=_headers(key)
    ) as response:
        return _read(response, on_text)


def _read(response, on_text: Callable[[str], bool]) -> tuple[str, dict, object]:
    text, usage, model, reason, size = "", {}, None, None, 0
    while (line := response.readline(MAX_RESPONSE)) and size < MAX_RESPONSE:
        size += len(line)
        if not line.startswith(b"data:"):
            continue
        event = read_object(line.removeprefix(b"data:"))
        kind = event.get("type")
        if kind == "error":
            detail = redact(str((event.get("error") or {}).get("message")))[:200]
            raise ServiceError(t("le service a échoué : {reason}", reason=detail))
        if kind == "message_start":
            message = event.get("message") or {}
            model, usage = message.get("model"), message.get("usage") or {}
        elif kind == "message_delta":
            usage = {**usage, **(event.get("usage") or {})}
            reason = (event.get("delta") or {}).get("stop_reason") or reason
        elif kind == "message_stop":
            break
        elif kind == "content_block_delta":
            delta = event.get("delta") or {}
            piece = delta.get("text") if delta.get("type") == "text_delta" else ""
            if isinstance(piece, str) and piece:
                text += piece
                if not on_text(text):
                    return text, usage, model  # plus personne n'attend la suite
    if reason == "refusal":
        raise ServiceError(t("ce modèle a refusé de répondre à cette demande"))
    if not reason or (reason == "max_tokens" and not text):
        raise ServiceError(t("la réponse a été coupée, repose ta question"))
    return text, usage, model


def models(address: str, key: str) -> dict:
    """La liste des modèles, telle que la donnerait un service au format d'OpenAI."""
    with reach(
        address, key, "models?limit=1000", seconds=15, own=_headers(key)
    ) as response:
        entries = read_object(response.read(MAX_RESPONSE)).get("data")
    found = [entry for entry in entries or [] if isinstance(entry, dict)]
    return {"data": [_entry(entry) for entry in found]}


def _entry(entry: dict) -> dict:
    abilities: dict = {"completion_chat": True}
    images = (entry.get("capabilities") or {}).get("image_input")
    if isinstance(images, dict):
        abilities["vision"] = images.get("supported")
    try:
        created = datetime.fromisoformat(str(entry.get("created_at"))).timestamp()
    except ValueError:
        created = 0
    return {
        "id": entry.get("id"),
        "created": created,
        "context_length": entry.get("max_input_tokens"),
        "description": entry.get("display_name"),
        "capabilities": abilities,
    }
