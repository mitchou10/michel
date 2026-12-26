import json

import pytest

from michel import settings
from michel.keys import Keys, origin
from michel.platforms.base import AI_KEY, SPEECH_KEY, VOICE_KEY, key_label
from michel.settings import Settings

OPENAI = "https://api.openai.com/v1"
MISTRAL = "https://api.mistral.ai/v1"


class Ring(dict):
    def get(self, name, default=""):
        return super().get(name, default)

    def store(self, key, name):
        self[name] = key

    def delete(self, name):
        self.pop(name, None)


@pytest.fixture
def ring():
    return Ring()


def test_a_key_only_goes_to_its_own_server(ring):
    keys = Keys(ring)
    keys.store(AI_KEY, Settings(base_url=OPENAI), "sk-openai")
    assert keys.get(AI_KEY, Settings(base_url=OPENAI)) == "sk-openai"
    for other in (
        MISTRAL,
        "https://api.openai.com:8443/v1",
        "http://api.openai.com/v1",
        "https://api.openai.com@pirate.exemple/v1",
        "https://api.openai.com.pirate.exemple/v1",
        "",
    ):
        assert keys.get(AI_KEY, Settings(base_url=other)) == ""
    # Ni vers la dictée, même au même endroit.
    assert keys.get(VOICE_KEY, Settings(voice_url=OPENAI)) == ""
    # Ni vers la lecture à voix haute.
    assert keys.get(SPEECH_KEY, Settings(speech_url=OPENAI)) == ""


def test_going_back_finds_the_key_again(ring):
    keys = Keys(ring)
    keys.store(AI_KEY, Settings(base_url=OPENAI), "a")
    keys.store(AI_KEY, Settings(base_url=MISTRAL), "b")
    assert keys.get(AI_KEY, Settings(base_url=OPENAI + "/")) == "a"
    keys.delete(AI_KEY, Settings(base_url=OPENAI))
    assert keys.get(AI_KEY, Settings(base_url=OPENAI)) == ""
    assert keys.get(AI_KEY, Settings(base_url=MISTRAL)) == "b"


def test_a_key_without_address_is_refused(ring):
    with pytest.raises(ValueError, match="adresse"):
        Keys(ring).store(VOICE_KEY, Settings(), "x")
    assert not ring


def test_keys_from_before_stay_with_their_service(ring, tmp_path):
    ring.update({AI_KEY: "ancienne", VOICE_KEY: "ancienne voix"})
    path = tmp_path / "config.json"
    old = {"base_url": OPENAI, "voice_url": "https://voix.exemple/v1"}
    path.write_text(json.dumps(old), encoding="utf-8")
    keys, config = Keys(ring), settings.load(path)
    assert keys.get(AI_KEY, config) == "ancienne"
    assert keys.get(VOICE_KEY, config) == "ancienne voix"

    config.base_url = config.voice_url = MISTRAL
    settings.save(config, path)
    config = settings.load(path)
    assert keys.get(AI_KEY, config) == keys.get(VOICE_KEY, config) == ""

    config.base_url = OPENAI
    assert keys.get(AI_KEY, config) == "ancienne"
    keys.store(AI_KEY, config, "nouvelle")
    assert keys.get(AI_KEY, config) == "nouvelle"
    keys.delete(AI_KEY, config)  # l'ancienne ne doit pas revenir
    assert keys.get(AI_KEY, config) == ""


@pytest.mark.parametrize("address", ["", "api.openai.com", "https://", "https://a:x/"])
def test_no_server_in_a_bad_address(address):
    assert origin(address) == ""


def test_a_key_shows_its_server_in_the_keyring():
    assert key_label(AI_KEY) == "Clé API de Michel"
    assert "api.mistral.ai" in key_label(f"{VOICE_KEY}@{origin(MISTRAL)}")
