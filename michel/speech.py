"""Lit un texte à voix haute, avec une voix de la machine ou celle d'un service.

Un service ne sert que si l'utilisateur l'a choisi : quand la voix de la machine manque,
Michel le dit, sans jamais se rabattre sur lui.
"""

import base64
import json
import re
import threading
from collections.abc import Callable
from dataclasses import replace
from typing import Any
from urllib.parse import urlsplit

from michel import elevenlabs, i18n, settings
from michel.catalog import Model, read_models, talks_aloud
from michel.i18n import t
from michel.llm import Recorder
from michel.platforms import system
from michel.platforms.base import SPEECH_KEY
from michel.redact import MASK, redact
from michel.render import clean
from michel.service import (
    MAX_RESPONSE,
    MAX_SOUND,
    ServiceError,
    host,
    reach,
    read_object,
)
from michel.settings import Settings

MAX_TEXT = 4000  # environ quatre minutes ; les services s'arrêtent vers là
SPEEDS = (0.75, 1.0, 1.25, 1.5)
_MISTRAL = "api.mistral.ai"
_LONG = 60  # au-delà, une commande ne s'épelle pas


def readable(text: str) -> str:
    """Ce qui se dit de `text` : sans secret, sans mise en forme ni code."""
    text = redact(text)
    code = t("Il y a du code, à l'écran.")
    text = re.sub(r"(?s)```.*?(?:```|\Z)", f"\n{code}\n", text)
    text = re.sub(
        r"`([^`\n]*)`",
        lambda m: m[1] if len(m[1]) <= _LONG else t("une longue commande, à l'écran"),
        text,
    )
    text = re.sub(r"!?\[([^\]\n]*)\]\([^)\n]*\)", r"\1", text)
    text = re.sub(r"\b[a-z][a-z0-9+.-]*://\S+", t("un lien"), text)
    text = text.replace(MASK, t("un secret masqué"))
    text = re.sub(r"(?m)^\s*(?:#+|>|[-*+•])\s+", "", text)
    text = re.sub(r"\*+|__+|~~|\|", " ", text)
    text = re.sub(r"\b(\d+)/100\b", lambda m: t("{n} sur 100", n=m[1]), text)
    text = re.sub(r"[ \t]+", " ", clean(text).replace("�", " "))
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(text) > MAX_TEXT:
        rest = t("La suite est à l'écran.")
        text = f"{text[:MAX_TEXT].rsplit(' ', 1)[0]}…\n{rest}"
    return text


def language(config: Settings) -> str:
    """Code de la langue lue : celle de Michel, sauf si l'utilisateur en choisit une."""
    if config.speech_language:
        return config.speech_language
    known = config.language in i18n.available()
    return (config.language if known else i18n.system_language())[:2]


def _whole(data: bytes) -> bytes:
    """Corrige la taille annoncée par un WAV envoyé au fil de l'eau."""
    place = data.find(b"data", 12)
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE" or place < 0:
        raise ServiceError(t("service incompatible (réponse inattendue)"))
    size = int.from_bytes(data[place + 4 : place + 8], "little")
    size = min(size, len(data) - place - 8)
    if not size:
        raise ServiceError(t("service incompatible (réponse inattendue)"))
    end = place + 8 + size
    return b"".join(
        (
            b"RIFF",
            (end - 8).to_bytes(4, "little"),
            data[8 : place + 4],
            size.to_bytes(4, "little"),
            data[place + 8 : end],
        )
    )


class Speech:
    def __init__(
        self,
        get_key: Callable[[str, Settings], str],
        record: Recorder,
        load: Callable[[], Settings] = settings.load,
        save: Callable[[Settings], None] = settings.save,
    ):
        self._get_key = get_key
        self._record = record
        self._load = load
        self._save = save
        self._lock = threading.Lock()
        self._turn = 0  # une lecture arrêtée ne doit plus rien jouer
        self._now: Any = None  # ce qui parle

    @property
    def enabled(self) -> bool:
        return self._load().speech_enabled

    @property
    def automatic(self) -> bool:
        config = self._load()
        return config.speech_enabled and config.speech_auto

    @property
    def online(self) -> bool:
        """L'utilisateur a-t-il choisi un service ?"""
        return self._load().speech_online

    @property
    def address(self) -> str:
        """Adresse qui reçoit le texte. Vide : il ne quitte pas la machine."""
        config = self._load()
        return config.speech_url if config.speech_online else ""

    @property
    def agreed(self) -> bool:
        """Le texte peut-il partir là où il irait maintenant ?"""
        config = self._load()
        if not config.speech_online:
            return True
        return bool(config.speech_agreed) and config.speech_agreed == config.speech_url

    def agree(self, address: str) -> None:
        """À n'appeler qu'après un oui, avec l'adresse que l'utilisateur a vue."""
        self._save(replace(self._load(), speech_agreed=address))

    # Lire

    def read(self, text: str, done: Callable[[str], object]) -> None:
        """Lit dans un autre fil. `done` y reçoit le problème, ou « ».

        Il n'est pas appelé si on arrête la lecture.
        """
        self.stop()
        turn = self._turn

        def work() -> None:
            try:
                self._speak(turn, readable(text))
                problem = ""
            except Exception as error:  # affiché à l'utilisateur
                problem = str(error)
            if turn == self._turn:
                done(problem)

        threading.Thread(target=work, daemon=True).start()

    def test(self) -> None:
        """Lit une phrase de Michel, qui peut partir sans accord. Attend la fin."""
        self.stop()
        self._speak(self._turn, t("Bonjour, je suis Michel. Voici ma voix."), True)

    def stop(self) -> None:
        """Se tait tout de suite."""
        with self._lock:
            self._turn += 1
            now, self._now = self._now, None
        if now:
            now.stop()

    def _hold(self, turn: int, thing: Any) -> bool:
        """Note ce qui va parler. False si on a demandé le silence entre-temps."""
        with self._lock:
            if turn != self._turn:
                return False
            self._now = thing
            return True

    def _speak(self, turn: int, text: str, trial: bool = False) -> None:
        config = self._load()
        if not config.speech_enabled:
            raise ServiceError(t("la lecture à voix haute est coupée"))
        if not text:
            return
        if not config.speech_online:
            with system().speaker() as speaker:
                if self._hold(turn, speaker):
                    voice, speed = config.speech_voice, config.speech_speed
                    speaker.say(text, language(config), voice, speed)
            return
        if not trial and config.speech_agreed != config.speech_url:
            raise ServiceError(t("tu n'as pas encore accepté d'envoyer ce texte ici"))
        sound = _whole(self._sound(config, text))
        player = system().player()
        if self._hold(turn, player):
            player.play(sound)

    # Le service

    def _sound(self, config: Settings, text: str) -> bytes:
        address, voice = config.speech_url, config.speech_tone
        key = self._get_key(SPEECH_KEY, config)
        if elevenlabs.at(address):
            if not voice:
                raise ServiceError(t("choisis d'abord une voix dans les réglages"))
            data = elevenlabs.sound(
                address, key, text, config.speech_model, voice, config.speech_speed
            )
        else:
            data = self._usual(address, key, text, config)
        name = config.speech_model or urlsplit(address).hostname or "?"
        try:
            # Compté au nombre d'appels : ces services ne donnent pas de tokens.
            self._record(name, None, None)
        except OSError:
            pass
        return data

    @staticmethod
    def _usual(address: str, key: str, text: str, config: Settings) -> bytes:
        """Le format d'OpenAI, ou celui de Mistral qui en est très proche."""
        mistral = host(address) == _MISTRAL
        fields = {
            "model": config.speech_model,
            "input": text,
            "voice_id" if mistral else "voice": config.speech_tone,
            "response_format": "wav",
        }
        body: dict = {name: value for name, value in fields.items() if value}
        if config.speech_speed != 1 and not mistral:
            body["speed"] = config.speech_speed
        data = json.dumps(body).encode()
        with reach(address, key, "audio/speech", data, seconds=120) as response:
            sound = response.read(MAX_SOUND)
        if not mistral:
            return sound
        try:
            return base64.b64decode(str(read_object(sound).get("audio_data")))
        except ValueError:
            return b""  # refusé ensuite, comme tout ce qui n'est pas un son

    def models(self) -> list[Model]:
        config = self._load()
        address, key = config.speech_url, self._get_key(SPEECH_KEY, config)
        if elevenlabs.at(address):
            found = elevenlabs.models(address, key)
        else:
            data = self._list(address, key, "models")
            found = read_models(data, talks_aloud)
        if not found:
            raise ServiceError(t("ce service n'annonce aucun modèle, écris son nom"))
        return found

    def tones(self) -> list[Model]:
        """Les voix du service. Leur numéro sert de nom, leur vrai nom d'explication."""
        config = self._load()
        address, key = config.speech_url, self._get_key(SPEECH_KEY, config)
        if elevenlabs.at(address):
            found = elevenlabs.voices(address, key)
        elif host(address) == _MISTRAL:
            place = address.rstrip("/").removesuffix("/v1")
            data = self._list(place, key, "v2/audio/voices?page_size=100")
            found = _tones(data.get("data"))
        else:
            found = _tones(self._list(address, key, "audio/voices").get("voices"))
        if not found:
            raise ServiceError(t("ce service n'annonce aucune voix, écris son nom"))
        return found

    @staticmethod
    def _list(address: str, key: str, path: str) -> dict:
        try:
            with reach(address, key, path) as response:
                return read_object(response.read(MAX_RESPONSE))
        except ServiceError as error:
            if error.status in {404, 405}:  # ce service n'a pas de liste
                return {}
            raise


def _tones(entries: object) -> list[Model]:
    found = []
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, str):
            entry = {"id": entry}
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            spoken = entry.get("languages")
            facts = [str(entry.get("name") or "")]
            if isinstance(spoken, list):
                facts.append(", ".join(str(code) for code in spoken))
            facts = [fact for fact in facts if fact and fact != entry["id"]]
            found.append(Model(entry["id"], " · ".join(facts)))
    return found


def local_voices(code: str) -> list[str]:
    """Les voix de la machine pour cette langue. Bloque : hors du fil GTK."""
    with system().speaker() as speaker:
        return speaker.voices(code)
