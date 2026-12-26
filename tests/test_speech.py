import base64
import json
import socket
import threading
import wave
from dataclasses import replace
from io import BytesIO
from types import SimpleNamespace

import pytest

from michel import speech as module
from michel.platforms.base import SPEECH_KEY
from michel.service import ServiceError
from michel.settings import Settings
from michel.speech import MAX_TEXT, Speech, language, readable


class Mouth:
    """Une voix de la machine, ou un lecteur de sons, qui ne fait pas de bruit."""

    def __init__(self, slow=False):
        self.said, self.stopped = [], threading.Event()
        self.started, self.slow = threading.Event(), slow

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        pass

    def say(self, *said):
        self.said.append(said)
        self.started.set()
        if self.slow:
            assert self.stopped.wait(5)

    play = say

    def stop(self):
        self.stopped.set()


@pytest.fixture
def mouth(monkeypatch):
    mouth = Mouth()
    fake = SimpleNamespace(speaker=lambda: mouth, player=lambda: mouth)
    monkeypatch.setattr(module, "system", lambda: fake)
    return mouth


@pytest.fixture
def config(server):
    address = f"http://127.0.0.1:{server.server_port}/v1"
    return Settings(
        language="fr",
        speech_enabled=True,
        speech_url=address,
        speech_model="parle-1",
        speech_tone="alloy",
        speech_agreed=address,
    )


@pytest.fixture
def calls():
    return []


@pytest.fixture
def speech(config, calls, mouth):
    def key(role, _config):
        assert role == SPEECH_KEY
        return "cle-lecture"

    return Speech(key, lambda *call: calls.append(call), lambda: config)


def read(speech, text) -> str:
    """Lit et attend la fin. Renvoie le problème."""
    over, problems = threading.Event(), []
    speech.read(text, lambda problem: (problems.append(problem), over.set()))
    assert over.wait(5)
    return problems[0]


def wav(sound=b"\1\0" * 50) -> bytes:
    file = BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        out.writeframes(sound)
    return file.getvalue()


# Ce qui se dit


def test_only_the_words_are_read():
    text = """## Résultat
**Confiance** : 40/100, voir [la doc](https://exemple.fr/a?b=c) ou https://x.fr/y.
- lance `ls -la`
```sh
rm -rf /
```
fin"""
    assert readable(text) == (
        "Résultat\nConfiance : 40 sur 100, voir la doc ou un lien\n"
        "lance ls -la\nIl y a du code, à l'écran.\nfin"
    )


def test_code_is_never_spelled_out():
    assert "rm" not in readable("Voici\n```\nrm -rf /")  # bloc jamais refermé
    assert "aaa" not in readable(f"lance `{'a' * 200}`")
    assert readable("```\nx\n```") == "Il y a du code, à l'écran."
    assert readable(" \n** **") == ""


def test_a_long_text_is_cut_on_a_word():
    said = readable("bonjour " * 2000)
    assert len(said) < MAX_TEXT + 40
    assert said.endswith("bonjour…\nLa suite est à l'écran.")


def test_secrets_are_neither_read_nor_sent(speech, config, server, mouth):
    secret = "sk-proj-abcdefghijklmnopqrstuvwxyz0123456789"
    server.sound = wav()
    for config.speech_online in (False, True):
        assert read(speech, f"Ta clé est api_key={secret} voilà") == ""
    assert secret not in mouth.said[0][0]
    assert "un secret masqué" in mouth.said[0][0]
    assert secret not in json.dumps(server.seen[0][2])


def test_language():
    assert language(Settings(language="en")) == "en"
    assert language(Settings(language="en", speech_language="de")) == "de"


# La voix de la machine


def test_off_then_local_by_default(speech, config, server, mouth):
    default = Settings()
    assert (default.speech_enabled, default.speech_auto) == (False, False)
    assert default.speech_online is False
    config.speech_enabled = False
    assert "coupée" in read(speech, "bonjour")
    assert mouth.said == []
    config.speech_enabled, config.speech_agreed = True, ""
    config.speech_voice, config.speech_speed = "Claire", 1.25
    assert speech.agreed
    assert speech.address == ""
    assert read(speech, "bonjour") == ""
    assert mouth.said == [("bonjour", "fr", "Claire", 1.25)]
    assert server.seen == []


def test_never_falls_back_on_the_service(speech, monkeypatch, server):
    def missing():
        raise OSError("aucune voix")

    monkeypatch.setattr(module, "system", lambda: SimpleNamespace(speaker=missing))
    assert read(speech, "bonjour") == "aucune voix"
    assert server.seen == []


def test_stopping_is_silent_and_final(speech, mouth):
    mouth.slow = True
    problems = []
    speech.read("bonjour", problems.append)
    assert mouth.started.wait(5)
    speech.stop()
    assert mouth.stopped.is_set()
    mouth.slow = False
    assert read(speech, "la suite") == ""
    assert [said[0] for said in mouth.said] == ["bonjour", "la suite"]
    assert problems == []


def test_a_sound_received_after_a_stop_is_not_played(speech, config, mouth):
    config.speech_online = True
    asked, go, over = threading.Event(), threading.Event(), threading.Event()

    def slow(*_args):
        asked.set()
        assert go.wait(5)
        return wav()

    speech._sound = slow

    def work():
        speech._speak(speech._turn, "bonjour")
        over.set()

    threading.Thread(target=work, daemon=True).start()
    assert asked.wait(5)
    speech.stop()
    go.set()
    assert over.wait(5)
    assert mouth.said == []


# Un service


@pytest.fixture
def online(config):
    config.speech_online = True


def test_nothing_leaves_without_consent(config, online, server, mouth):
    kept = [replace(config, speech_agreed="")]
    speech = Speech(lambda *_: "", lambda *_: None, lambda: kept[-1], kept.append)
    assert not speech.agreed
    assert "pas encore accepté" in read(speech, "bonjour")
    assert server.seen == []
    speech.agree(speech.address)
    server.sound = wav()
    assert speech.agreed
    assert read(speech, "bonjour") == ""
    kept.append(replace(kept[-1], speech_url="http://localhost:1/v1"))
    assert not speech.agreed  # l'accord ne suit pas vers une autre adresse


def test_a_sample_says_only_words_of_michel(speech, config, online, server, mouth):
    config.speech_agreed = ""
    server.sound = wav()
    speech.test()
    assert server.seen[0][2]["input"] == "Bonjour, je suis Michel. Voici ma voix."
    assert len(mouth.said) == 1


def test_the_format_of_openai(speech, config, online, server, mouth, calls):
    server.sound = wav()
    config.speech_speed = 1.5
    assert read(speech, "bonjour") == ""
    path, authorization, body = server.seen[0]
    assert (path, authorization) == ("/v1/audio/speech", "Bearer cle-lecture")
    assert body == {
        "model": "parle-1",
        "input": "bonjour",
        "voice": "alloy",
        "response_format": "wav",
        "speed": 1.5,
    }
    assert mouth.said == [(wav(),)]
    assert calls == [("parle-1", None, None)]


def test_the_format_of_mistral(speech, config, online, server, mouth, monkeypatch):
    monkeypatch.setattr(module, "_MISTRAL", "127.0.0.1")
    config.speech_speed = 1.5  # ce service n'a pas de vitesse
    answer = {"audio_data": base64.b64encode(wav()).decode()}
    server.sound = json.dumps(answer).encode()
    assert read(speech, "bonjour") == ""
    assert server.seen[0][2] == {
        "model": "parle-1",
        "input": "bonjour",
        "voice_id": "alloy",
        "response_format": "wav",
    }
    assert mouth.said == [(wav(),)]
    server.sound = b'{"audio_data": "a"}'
    assert "incompatible" in read(speech, "bonjour")
    server.answer = '{"data": [{"id": "v1", "name": "Marie", "languages": ["fr"]}]}'
    assert [(v.name, v.facts) for v in speech.tones()] == [("v1", "Marie · fr")]
    assert server.seen[-1][0].startswith("/v2/audio/voices")


def test_the_format_of_elevenlabs(speech, config, online, server, mouth, monkeypatch):
    monkeypatch.setattr("michel.elevenlabs.HOST", "127.0.0.1")
    config.speech_tone, config.speech_speed = "a/b", 1.5
    server.sound = wav()
    assert read(speech, "bonjour") == ""
    path, authorization, body = server.seen[0]
    assert path == "/v1/text-to-speech/a%2Fb?output_format=wav_24000"
    assert authorization is None
    assert server.heads[0]["Xi-Api-Key"] == "cle-lecture"
    assert body == {
        "text": "bonjour",
        "model_id": "parle-1",
        "voice_settings": {"speed": 1.2},
    }
    server.answer = '{"voices": [{"voice_id": "v1", "name": "Marie"}, {}, 3]}'
    assert [(v.name, v.facts) for v in speech.tones()] == [("v1", "Marie")]
    assert server.seen[-1][0].startswith("/v2/voices")
    server.answer = """[{"model_id": "m1", "can_do_text_to_speech": true},
        {"model_id": "m2", "can_do_text_to_speech": false}]"""
    assert [model.name for model in speech.models()] == ["m1"]
    config.speech_tone = ""
    assert "choisis d'abord une voix" in read(speech, "bonjour")


def test_voices_of_a_local_service(speech, server):
    server.answer = '{"voices": ["ff_siwis", {"id": "af_sky", "name": "Sky"}]}'
    found = [(voice.name, voice.facts) for voice in speech.tones()]
    assert found == [("ff_siwis", ""), ("af_sky", "Sky")]
    server.status = 404
    with pytest.raises(ServiceError, match="aucune voix"):
        speech.tones()


@pytest.mark.parametrize("size", [0, 0xFFFFFFFF])
def test_a_sound_sent_as_it_comes_has_its_size_fixed(
    speech, online, server, mouth, size
):
    good = wav()
    server.sound = good[:40] + size.to_bytes(4, "little") + good[44:]
    problem = read(speech, "bonjour")
    if size:
        assert mouth.said == [(good,)]
    else:
        assert "incompatible" in problem


@pytest.mark.parametrize("sound", [b"ID3 un mp3", b"RIFF1234WAVE", b"{}"])
def test_what_is_not_a_sound_is_not_played(speech, online, server, mouth, sound):
    server.sound = sound
    assert "incompatible" in read(speech, "bonjour")
    assert mouth.said == []


def test_a_refusal_is_told(speech, online, server, mouth):
    server.status = 401
    assert "clé API refusée" in read(speech, "bonjour")
    assert mouth.said == []


# Speech Dispatcher


class Dispatcher:
    """Le vrai dialogue, sans le son."""

    def __init__(self, path, modules):
        self.orders, self.text, self.modules = [], [], modules
        self.finish = True
        self.speaking = threading.Event()
        self._door = socket.socket(socket.AF_UNIX)
        self._door.bind(path)
        self._door.listen()
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while True:
            try:
                link, _ = self._door.accept()
            except OSError:
                return
            with link, link.makefile("rwb", 0) as line:
                self._talk(line)

    def close(self):
        self._door.close()

    def _talk(self, line):
        def tell(*lines):
            line.write("".join(f"{x}\r\n" for x in lines).encode())

        while order := line.readline().decode().strip():
            self.orders.append(order)
            if order == "LIST OUTPUT_MODULES":
                tell(*(f"250-{name}" for name in self.modules), "250 OK")
            elif order == "GET OUTPUT_MODULE":
                tell(f"251-{self.modules[0]}", "251 OK")
            elif order.startswith("LIST SYNTHESIS_VOICES"):
                tell("249-Claire\tfr\tnone", "249-Claire+x\tfr\tx")
                tell("249-Bob\ten\tnone", "249 OK")
            elif order == "SPEAK":
                tell("230 OK")
                while (text := line.readline().decode().rstrip("\r\n")) != ".":
                    self.text.append(text)
                tell("225-1", "225 OK", "701-1", "701-1", "701 BEGIN")
                self.speaking.set()
                if self.finish:
                    tell("702-1", "702-1", "702 END")
            elif order == "CANCEL SELF":
                tell("210 OK", "703-1", "703-1", "703 CANCELED")
            else:
                tell("200 OK")


@pytest.fixture
def dispatcher(tmp_path, monkeypatch):
    opened = []

    def start(*modules):
        path = str(tmp_path / "voix.sock")
        monkeypatch.setenv("SPEECHD_ADDRESS", f"unix_socket:{path}")
        opened.append(Dispatcher(path, modules))
        return opened[0]

    yield start
    for one in opened:
        one.close()


@pytest.mark.linux
def test_the_voice_of_linux(dispatcher):
    from michel.platforms.linux.speaker import Speaker

    fake = dispatcher("en-ligne", "espeak-ng")
    with Speaker() as speaker:
        assert speaker.voices("fr") == ["Claire"]
        speaker.say("un\n.\nQUIT", "fr", "Claire", 1.5)
    assert fake.text == ["un", "..", "QUIT"]  # un point seul finirait le texte
    assert "SET SELF OUTPUT_MODULE espeak-ng" in fake.orders  # jamais l'autre
    for order in ("LANGUAGE fr", "SYNTHESIS_VOICE Claire", "RATE 50"):
        assert f"SET SELF {order}" in fake.orders


@pytest.mark.linux
def test_the_voice_of_linux_stops_at_once(dispatcher):
    from michel.platforms.linux.speaker import Speaker

    fake = dispatcher("espeak-ng")
    fake.finish = False
    over = threading.Event()
    with Speaker() as speaker:

        def work():
            speaker.say("long", "fr", "", 1)
            over.set()

        threading.Thread(target=work, daemon=True).start()
        assert fake.speaking.wait(5)
        speaker.stop()
        assert over.wait(5)
    assert "CANCEL SELF" in fake.orders
    assert not any("SYNTHESIS_VOICE " in order for order in fake.orders[-4:])


@pytest.mark.linux
def test_no_local_voice_on_linux(dispatcher, monkeypatch, tmp_path):
    from michel.platforms.linux import speaker

    dispatcher("en-ligne")
    with pytest.raises(OSError, match="speech-dispatcher-espeak-ng"):
        speaker.Speaker().__enter__()
    monkeypatch.setenv("SPEECHD_ADDRESS", f"unix_socket:{tmp_path / 'rien'}")
    monkeypatch.setenv("PATH", "")
    with pytest.raises(OSError, match="aucune voix n'est installée"):
        speaker.Speaker()
