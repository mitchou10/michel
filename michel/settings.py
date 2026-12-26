"""Réglages, dans ~/.config/michel/config.json. La clé API va dans le trousseau."""

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from michel import journal
from michel.i18n import N
from michel.platforms import system

OPENAI_URL = "https://api.openai.com/v1"
ANALYSIS_PROMPT = N(
    "Tu es un analyste en sécurité sous Linux. Juge si l'élément fourni est légitime. "
    "Explique ton avis en deux phrases simples."
)
CHAT_PROMPT = N(
    "Tu es Michel, un assistant de bureau sous Linux, attentif à la sécurité. "
    "Réponds simplement, en trois phrases au plus."
)
# Anciens prompts par défaut, d'avant le choix de la langue.
_OLD_PROMPTS = {
    "Tu es un analyste en sécurité sous Linux. Juge si l'élément fourni est légitime. "
    "Explique ton avis en deux phrases simples, en français.": ANALYSIS_PROMPT,
    "Tu es Michel, un assistant de bureau sous Linux, attentif à la sécurité. "
    "Réponds en français, simplement, en trois phrases au plus.": CHAT_PROMPT,
}


CLIPBOARD = {
    "off": N("Ne rien faire"),
    "alert": N("Alerter si c'est suspect"),
    "offer": N("Toujours proposer de l'analyser"),
}


@dataclass
class Settings:
    enabled: bool = False
    base_url: str = OPENAI_URL
    model: str = ""
    analysis_prompt: str = ANALYSIS_PROMPT
    chat_prompt: str = CHAT_PROMPT
    # Dollars par million de tokens. 0 : prix inconnu.
    price_sent: float = 0.0
    price_received: float = 0.0
    language: str = ""  # vide : celle du système
    keep_chats: bool = True  # garder les conversations sur le disque
    clipboard: str = "off"  # à chaque copie : une des valeurs de CLIPBOARD
    watch_processes: bool = False  # alerter si un processus est suspect
    watch_downloads: bool = False  # alerter si un téléchargement est suspect
    icon: str = ""  # vide : la pastille ; sinon une clé de `icon.ICONS`
    ai_declined: bool = False  # ne plus proposer l'IA à l'ouverture
    vision_model: str = ""  # pour les images ; vide : le même
    vision_checked: str = ""  # service et modèle qui ont réussi l'essai
    voice_enabled: bool = False  # rien ne part tant que c'est coupé
    voice_same: bool = False  # l'adresse et la clé de l'IA
    voice_url: str = ""
    voice_model: str = ""
    voice_language: str = ""  # vide : celle de Michel ; sinon voir `voice.LANGUAGES`
    voice_agreed: str = ""  # adresse à qui l'utilisateur accepte d'envoyer sa voix
    speech_enabled: bool = False  # Michel ne parle pas sans qu'on le lui demande
    speech_auto: bool = False  # lire chaque réponse, sans clic
    speech_language: str = ""  # vide : celle de Michel
    speech_speed: float = 1.0
    speech_voice: str = ""  # voix de la machine ; vide : celle du système
    speech_online: bool = False  # un service, au lieu de la voix de la machine
    speech_url: str = ""
    speech_model: str = ""
    speech_tone: str = ""  # voix du service
    speech_agreed: str = ""  # adresse à qui l'utilisateur accepte d'envoyer le texte
    journal_enabled: bool = True  # un audit a besoin de ce qui précède le problème
    journal_days: int = 90
    journal_size: int = 50  # Mo
    journal_detailed_until: float = 0.0  # le contenu aussi, jusqu'à cette heure
    # Adresses des clés gardées avant qu'elles portent le nom de leur serveur.
    old_key_for: str = ""
    old_voice_key_for: str = ""

    @property
    def price(self) -> tuple[float, float] | None:
        both = (self.price_sent, self.price_received)
        return both if all(0 < value < 1e6 for value in both) else None


def config_path() -> Path:
    return system().config_dir() / "michel" / "config.json"


def load(path: Path | None = None) -> Settings:
    try:
        data = json.loads((path or config_path()).read_text(encoding="utf-8"))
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
    for name in ("analysis_prompt", "chat_prompt"):
        if name in valid:
            valid[name] = _OLD_PROMPTS.get(valid[name], valid[name])
    found = Settings(**valid)
    # Ces clés appartiennent aux services réglés à ce moment-là, et à aucun autre.
    if "old_key_for" not in data:
        found.old_key_for = found.base_url
    if "old_voice_key_for" not in data:
        found.old_voice_key_for = found.voice_url
    return found


_ADDRESSES = {"base_url", "voice_url", "speech_url", "voice_agreed", "speech_agreed"}
_PRIVATE = {"analysis_prompt", "chat_prompt"}
_WATCHES = {"watch_processes", "watch_downloads", "journal_enabled"}


def _weaker(name: str, new: object) -> bool:
    """Une protection en moins, ou un nouveau destinataire."""
    return bool(
        (name in _ADDRESSES and new)
        or (name in _WATCHES and not new)
        or (name == "clipboard" and new == "off")
        or name in {"journal_days", "journal_size", "journal_detailed_until"}
    )


def _note(before: Settings, after: Settings) -> None:
    for name, new in asdict(after).items():
        old = getattr(before, name)
        if new != old and not name.startswith("old_"):
            shown = {} if name in _PRIVATE else {"before": old, "after": new}
            journal.write(
                "settings",
                name,
                security=_weaker(name, new),
                force=before.journal_enabled,  # la coupure doit laisser une trace
                **shown,
            )


def save(settings: Settings, path: Path | None = None) -> None:
    before = load(path)
    _write(settings, path or config_path())
    _note(before, settings)


def _write(settings: Settings, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(asdict(settings), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    temporary.chmod(0o600)
    temporary.replace(path)


def read_price(text: str) -> float:
    """« 2,50 » ou « 2.5 $ ». 0 si ce n'est pas un prix."""
    try:
        value = float(text.replace("$", "").replace(",", ".").strip())
    except ValueError:
        return 0.0
    return value if 0 < value < 1e6 else 0.0
