import io
import json
import wave
from email import message_from_bytes, policy

import pytest

from michel import i18n
from michel.platforms.base import AI_KEY, SOUND_RATE, VOICE_KEY
from michel.service import ServiceError
from michel.settings import Settings
from michel.voice import AUTO, MAX_TEXT, Voice, beep, heard, spoken, wav

KEYS = {AI_KEY: "cle-ia", VOICE_KEY: "cle-voix"}


def key(role, _config):
    return KEYS[role]


@pytest.fixture
def config(server):
    server.answer = '{"text": "Bonjour Michel."}'
    return Settings(
        base_url="https://ia.exemple/v1",
        language="fr",
        voice_enabled=True,
        voice_url=f"http://127.0.0.1:{server.server_port}/v1",
        voice_model="whisper-1",
        voice_agreed=f"http://127.0.0.1:{server.server_port}/v1",
    )


@pytest.fixture
def calls():
    return []


@pytest.fixture
def voice(config, calls):
    return Voice(key, lambda *call: calls.append(call), lambda: config)


def sent(server) -> dict:
    """Les champs du dernier formulaire reçu."""
    form = message_from_bytes(server.seen[-1][2], policy=policy.HTTP)
    return {
        part["Content-Disposition"].params["name"]: part.get_payload(decode=True)
        for part in form.iter_parts()
    }


def test_sound_becomes_text(voice, server):
    sound = b"RIFF\r\n--\x00\xff\r\n"
    assert voice.transcribe(sound) == "Bonjour Michel."
    path, authorization, _ = server.seen[0]
    assert (path, authorization) == ("/v1/audio/transcriptions", "Bearer cle-voix")
    assert sent(server) == {
        "model": b"whisper-1",
        "language": b"fr",
        "file": sound,
    }


def test_off_by_default_and_sends_nothing(voice, config, server):
    assert Settings().voice_enabled is False
    config.voice_enabled = False
    for use in (voice.test, lambda: voice.transcribe(b"x")):
        with pytest.raises(ServiceError, match="coupée"):
            use()
    assert server.seen == []


def test_local_service_without_key_or_model(config, server, calls):
    config.voice_model = ""
    record = lambda *call: calls.append(call)  # noqa: E731
    assert Voice(lambda *_: "", record, lambda: config).transcribe(b"x")
    assert server.seen[0][1] is None
    assert "model" not in sent(server)
    assert calls == [("127.0.0.1", None, None)]


def test_the_ai_key_only_goes_to_the_ai_address(voice, config, server):
    voice.test()
    config.voice_same = True
    config.base_url, config.voice_url = config.voice_url, "https://voix.exemple/v1"
    voice.test()
    assert [seen[1] for seen in server.seen] == ["Bearer cle-voix", "Bearer cle-ia"]


def test_test_sends_a_generated_sound(voice, server):
    voice.test()
    with wave.open(io.BytesIO(sent(server)["file"])) as sound:
        assert sound.getnframes() == sound.getframerate() == 16_000
    assert sent(server)["file"] == wav(beep())


def test_a_voice_only_goes_to_an_accepted_address(voice, config, server):
    config.voice_agreed = ""
    for _ in range(2):
        assert not voice.agreed
        with pytest.raises(ServiceError, match="accepté"):
            voice.transcribe(b"x")
        # Accepter une adresse ne vaut pas pour une autre.
        config.voice_agreed = "https://autre.exemple/v1"
    assert server.seen == []
    voice.test()  # son fabriqué : rien de privé
    assert len(server.seen) == 1


def test_agreement_is_kept_for_the_address_shown(config):
    kept = []
    voice = Voice(key, lambda *_: None, lambda: config, kept.append)
    shown = voice.address
    config.voice_url = "https://nouvelle.exemple/v1"
    voice.agree(shown)
    assert kept[0].voice_agreed == shown and kept[0].voice_model == "whisper-1"
    assert not Voice(key, lambda *_: None, lambda: kept[0]).agreed


def test_no_address_is_never_accepted():
    assert not Voice(key, lambda *_: None, lambda: Settings()).agreed


@pytest.mark.parametrize(
    ("sound", "expected"),
    [
        (b"", False),
        (b"\x01", False),
        (bytes(SOUND_RATE * 2), False),
        (b"\x05\x00\xfb\xff" * SOUND_RATE, False),
        (b"\x00\x80" * 10, True),
        (beep(), True),
    ],
    # Sans noms, pytest y mettrait tout le son : trop long pour Windows.
    ids=["vide", "un octet", "zéros", "souffle", "fort", "bip"],
)
def test_silence_is_not_sent(sound, expected):
    assert heard(sound) is expected


@pytest.mark.parametrize("url", ["http://exemple.fr/v1", "file:///etc/passwd", ""])
def test_unsafe_address(voice, config, url):
    config.voice_url = url
    with pytest.raises(ServiceError, match="https://"):
        voice.test()


@pytest.mark.parametrize(
    ("status", "message"),
    [(302, "302"), (401, "clé API refusée"), (404, "introuvable"), (500, "500")],
)
def test_service_errors(voice, server, calls, status, message):
    server.status = status
    with pytest.raises(ServiceError, match=message):
        voice.test()
    assert len(server.seen) == 1 and calls == []  # redirection jamais suivie


@pytest.mark.parametrize("answer", ["", "bonjour", "[]", "{}", '{"text": 3}'])
def test_unexpected_answer(voice, server, answer):
    server.answer = answer
    with pytest.raises(ServiceError, match="inattendue"):
        voice.test()


def test_nobody_answers(voice, config):
    config.voice_url = "http://127.0.0.1:1/v1"
    with pytest.raises(ServiceError, match="injoignable"):
        voice.test()


def test_received_text_is_cleaned_and_limited(voice, server):
    server.answer = json.dumps({"text": " a\r\nb\u202ec\x1b[2J\u2028d "})
    assert voice.transcribe(b"x") == "a b�c�[2J d"
    server.answer = json.dumps({"text": "a" * 100_000})
    assert voice.transcribe(b"x") == "a" * MAX_TEXT + "…"


def test_call_is_counted_and_never_blocks_the_text(voice, config, server, calls):
    usage = {"type": "tokens", "input_tokens": 14, "output_tokens": 4}
    server.answer = json.dumps({"text": "ok", "usage": usage})
    config.price_sent = config.price_received = 2.0
    voice.test()
    assert calls == [("whisper-1", usage, None)]  # jamais au prix de l'IA

    def broken(*_call):
        raise OSError

    assert Voice(key, broken, lambda: config).transcribe(b"x") == "ok"


def test_spoken_language(monkeypatch):
    monkeypatch.setattr(i18n, "system_language", lambda: "en")
    assert spoken(Settings()) == "en"
    assert spoken(Settings(language="fr")) == "fr"
    assert spoken(Settings(language="fr", voice_language="de")) == "de"
    assert spoken(Settings(language="fr", voice_language=AUTO)) == ""


def test_models_that_hear(voice, server, config):
    names = ["gpt-5", "whisper-1", "gpt-4o-transcribe", "voxtral-mini-latest"]
    server.answer = json.dumps({"data": [{"id": name} for name in names]})
    found = {model.name for model in voice.models()}
    assert found == set(names[1:])
    assert server.seen == [("/v1/models", "Bearer cle-voix", None)]
    server.answer = '{"data": [{"id": "gpt-5"}]}'
    for server.status in (200, 404):
        with pytest.raises(ServiceError, match="aucun modèle"):
            voice.models()
    server.status = 401
    with pytest.raises(ServiceError, match="clé API refusée"):
        voice.models()


def test_elevenlabs_has_its_own_way(voice, config, server, monkeypatch):
    monkeypatch.setattr("michel.elevenlabs.HOST", "127.0.0.1")
    config.voice_model = ""
    assert [model.name for model in voice.models()] == ["scribe_v2"]
    assert server.seen == []  # le service ne dit pas lesquels écoutent
    assert voice.transcribe(b"son") == "Bonjour Michel."
    path, authorization, _ = server.seen[0]
    assert (path, authorization) == ("/v1/speech-to-text", None)
    assert server.heads[0]["Xi-Api-Key"] == "cle-voix"
    fields = {"model_id": b"scribe_v2", "language_code": b"fr", "file": b"son"}
    assert sent(server) == fields
