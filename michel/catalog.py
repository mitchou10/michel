"""Lit la liste des modèles d'un service compatible OpenAI.

Seul `id` est garanti. Les autres champs varient d'un service à l'autre : on montre ceux
qui sont là, sans rien déduire quand ils manquent.
"""

import re
import time
from dataclasses import dataclass

# Faute de mieux, les modèles qui ne conversent pas se reconnaissent à leur nom.
_NOT_CHAT = re.compile(
    r"embed|whisper|\btts\b|dall-e|moderation|transcribe|realtime|\bimage\b|\bsora\b",
    re.I,
)
_CONTEXT = ("context_length", "context_window", "max_context_length", "max_model_len")


@dataclass(frozen=True)
class Model:
    name: str
    facts: str = ""  # date, propriétaire, contexte, prix
    description: str = ""
    created: int = 0


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _number(value) -> float:
    """Nombre positif, ou 0 si la valeur est absente ou inutilisable."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0
    return number if 0 < number < 1e12 else 0


def _talks(entry: dict) -> bool:
    chat = _dict(entry.get("capabilities")).get("completion_chat")
    if isinstance(chat, bool):
        return chat
    outputs = _dict(entry.get("architecture")).get("output_modalities")
    if isinstance(outputs, list):
        return "text" in outputs
    return not _NOT_CHAT.search(entry["id"])


def _price(entry: dict) -> str:
    """Prix en dollars par token, convertis pour un million de tokens."""
    pricing = _dict(entry.get("pricing"))
    values = [_number(pricing.get(k)) * 1e6 for k in ("prompt", "completion")]
    if not all(values):
        return ""
    sent, received = (f"{v:.2f}".replace(".", ",") for v in values)
    return f"{sent} $ envoyé, {received} $ reçu par million de tokens"


def _model(entry: dict) -> Model:
    facts = []
    created = int(_number(entry.get("created")))
    if created:
        facts.append(time.strftime("créé le %d/%m/%Y", time.gmtime(created)))
    owner = entry.get("owned_by")
    if isinstance(owner, str) and owner:
        facts.append(f"par {owner[:60]}")
    context = next((n for k in _CONTEXT if (n := _number(entry.get(k)))), 0)
    if context:
        facts.append(f"contexte de {int(context):,} tokens".replace(",", " "))
    if price := _price(entry):
        facts.append(price)
    text = entry.get("description")
    text = " ".join(text.split()) if isinstance(text, str) else ""
    if len(text) > 200:
        text = text[:199] + "…"
    return Model(entry["id"], " · ".join(facts), text, created)


def read_models(data: dict) -> list[Model]:
    """Modèles qui savent converser, les plus récents d'abord."""
    entries = data.get("data")
    found = {
        entry["id"]: _model(entry)
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
        if entry["id"] and _talks(entry)
    }
    return sorted(found.values(), key=lambda m: (-m.created, m.name))[:500]
