"""Lit la liste des modèles d'un service compatible OpenAI.

Seul `id` est garanti. Les autres champs varient d'un service à l'autre : on montre ceux
qui sont là, sans rien déduire quand ils manquent.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from michel.i18n import day, number, t

# Faute de mieux, les modèles qui ne conversent pas se reconnaissent à leur nom.
_NOT_CHAT = re.compile(
    r"embed|whisper|\btts\b|dall-e|moderation|transcribe|realtime|\bimage\b|\bsora\b",
    re.I,
)
_HEARS = re.compile(r"whisper|transcri|voxtral|parakeet|canary|\bstt\b", re.I)
_ALOUD = re.compile(r"tts|speech|kokoro|piper|orpheus", re.I)
_CONTEXT = ("context_length", "context_window", "max_context_length", "max_model_len")


@dataclass(frozen=True)
class Model:
    name: str
    facts: str = ""  # date, propriétaire, contexte, prix
    description: str = ""
    created: int = 0
    price: tuple[float, float] | None = None  # dollars par million de tokens
    sees: bool | None = None  # lit les images ; None si le service ne le dit pas


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _number(value) -> float:
    """Nombre positif, ou 0 si la valeur est absente ou inutilisable."""
    try:
        found = float(value)
    except (TypeError, ValueError):
        return 0
    return found if 0 < found < 1e12 else 0


def _talks(entry: dict) -> bool:
    chat = _dict(entry.get("capabilities")).get("completion_chat")
    if isinstance(chat, bool):
        return chat
    outputs = _dict(entry.get("architecture")).get("output_modalities")
    if isinstance(outputs, list):
        return "text" in outputs
    return not _NOT_CHAT.search(entry["id"])


def hears(entry: dict) -> bool:
    return bool(_HEARS.search(entry["id"]))


def talks_aloud(entry: dict) -> bool:
    return bool(_ALOUD.search(entry["id"]))


def _sees(entry: dict) -> bool | None:
    """Seulement ce que le service annonce : le nom d'un modèle trompe trop souvent."""
    vision = _dict(entry.get("capabilities")).get("vision")
    if isinstance(vision, bool):
        return vision
    inputs = _dict(entry.get("architecture")).get("input_modalities")
    return "image" in inputs if isinstance(inputs, list) else None


def _price(entry: dict) -> tuple[float, float] | None:
    """Le service donne des dollars par token, on les compte par million."""
    pricing = _dict(entry.get("pricing"))
    sent, received = (
        round(_number(pricing.get(key)) * 1e6, 6) for key in ("prompt", "completion")
    )
    return (sent, received) if sent and received else None


def _model(entry: dict) -> Model:
    facts = []
    created = int(_number(entry.get("created")))
    if 0 < created < 4e9:  # au-delà, ce ne sont pas des secondes
        when = datetime.fromtimestamp(created, UTC)
        facts.append(t("créé le {date}", date=day(when, year=True)))
    owner = entry.get("owned_by")
    if isinstance(owner, str) and owner:
        facts.append(t("par {owner}", owner=owner[:60]))
    context = next((n for k in _CONTEXT if (n := _number(entry.get(k)))), 0)
    if context:
        facts.append(t("contexte de {n} tokens", n=number(int(context))))
    price = _price(entry)
    if price:
        sent, received = (number(value, 2) for value in price)
        facts.append(
            t(
                "{sent} $ envoyé, {received} $ reçu par million de tokens",
                sent=sent,
                received=received,
            )
        )
    sees = _sees(entry)
    if sees:
        facts.append(t("lit les images"))
    text = entry.get("description")
    text = " ".join(text.split()) if isinstance(text, str) else ""
    if len(text) > 200:
        text = text[:199] + "…"
    return Model(entry["id"], " · ".join(facts), text, created, price, sees)


def read_models(data: dict, useful: Callable[[dict], bool] = _talks) -> list[Model]:
    """Modèles qui savent converser, ou `useful`, les plus récents d'abord."""
    entries = data.get("data")
    found = {
        entry["id"]: _model(entry)
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
        if entry["id"] and useful(entry)
    }
    return sorted(found.values(), key=lambda m: (-m.created, m.name))[:500]
