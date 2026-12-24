"""Réglages, dans ~/.config/michel/config.json. La clé API va dans le trousseau."""

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

OPENAI_URL = "https://api.openai.com/v1"
ANALYSIS_PROMPT = (
    "Tu es un analyste en sécurité sous Linux. Juge si l'élément fourni est légitime. "
    "Explique ton avis en deux phrases simples, en français."
)
CHAT_PROMPT = (
    "Tu es Michel, un assistant de bureau sous Linux, attentif à la sécurité. "
    "Réponds en français, simplement, en trois phrases au plus."
)


@dataclass
class Settings:
    enabled: bool = False
    base_url: str = OPENAI_URL
    model: str = ""
    analysis_prompt: str = ANALYSIS_PROMPT
    chat_prompt: str = CHAT_PROMPT


def config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "michel" / "config.json"


def load(path: Path | None = None) -> Settings:
    try:
        data = json.loads((path or config_path()).read_text())
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    # Une valeur absente ou du mauvais type garde son défaut.
    valid = {
        f.name: data[f.name]
        for f in fields(Settings)
        if type(data.get(f.name)) is f.type
    }
    return Settings(**valid)


def save(settings: Settings, path: Path | None = None) -> None:
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False))
    temporary.chmod(0o600)
    temporary.replace(path)
