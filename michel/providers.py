"""Fournisseurs d'IA connus de Michel.

Tous acceptent le format d'OpenAI, sauf Anthropic et ElevenLabs.

Rien n'est envoyé d'ici : c'est un carnet d'adresses pour les réglages.
"""

from dataclasses import dataclass
from urllib.parse import urlsplit

from michel import anthropic, elevenlabs
from michel.i18n import N, t

FREE = N("gratuit")
PAID = N("payant")
LIMITED = N("payant, ou gratuit avec des limites")


@dataclass(frozen=True)
class Provider:
    name: str
    address: str
    cost: str
    chats: bool = False  # répond aux questions
    hears: bool = False  # transforme une voix en texte
    speaks: bool = False  # lit un texte à voix haute
    tried: bool = False  # essayé pour de vrai avec Michel

    @property
    def local(self) -> bool:
        return urlsplit(self.address).hostname == "127.0.0.1"

    @property
    def about(self) -> str:
        place = (
            t("Sur ta machine, {cost}, sans clé", cost=t(self.cost))
            if self.local
            else t("En ligne, {cost}, avec une clé", cost=t(self.cost))
        )
        parts = [place, self.address]
        if not self.tried:
            parts.append(t("Pas encore essayé avec Michel"))
        return "\n".join(parts)


# Ceux qui tournent sur la machine d'abord.
PROVIDERS = (
    Provider("Ollama", "http://127.0.0.1:11434/v1", FREE, chats=True),
    Provider("LM Studio", "http://127.0.0.1:1234/v1", FREE, chats=True),
    Provider("llama.cpp", "http://127.0.0.1:8080/v1", FREE, chats=True, tried=True),
    Provider("vLLM", "http://127.0.0.1:8000/v1", FREE, chats=True),
    Provider("whisper.cpp", "http://127.0.0.1:8910/v1", FREE, hears=True, tried=True),
    Provider("Speaches", "http://127.0.0.1:8000/v1", FREE, hears=True, speaks=True),
    Provider("Kokoro-FastAPI", "http://127.0.0.1:8880/v1", FREE, speaks=True),
    # Ses modèles qui parlent ferment le 6 janvier 2027 : pas proposé pour ça.
    Provider("OpenAI", "https://api.openai.com/v1", PAID, chats=True, hears=True),
    Provider("Anthropic", f"https://{anthropic.HOST}/v1", PAID, chats=True),
    Provider(
        "Mistral",
        "https://api.mistral.ai/v1",
        PAID,
        chats=True,
        hears=True,
        speaks=True,
    ),
    Provider(
        "Google Gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai",
        LIMITED,
        chats=True,
    ),
    Provider("Groq", "https://api.groq.com/openai/v1", LIMITED, chats=True, hears=True),
    Provider(
        "OpenRouter", "https://openrouter.ai/api/v1", LIMITED, chats=True, hears=True
    ),
    Provider(
        "ElevenLabs", f"https://{elevenlabs.HOST}/v1", LIMITED, hears=True, speaks=True
    ),
)
CHATTING = tuple(p for p in PROVIDERS if p.chats)
HEARING = tuple(p for p in PROVIDERS if p.hears)
SPEAKING = tuple(p for p in PROVIDERS if p.speaks)


def find(address: str, among: tuple[Provider, ...]) -> Provider | None:
    """Le fournisseur qui a cette adresse, ou None si elle a été écrite à la main."""
    wanted = address.strip().rstrip("/").replace("://localhost:", "://127.0.0.1:")
    return next((p for p in among if p.address == wanted), None)
