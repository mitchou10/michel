import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from michel import settings
from michel.actions import actions_for
from michel.llm import Brain, LLMError
from michel.redact import MASK, looks_like_password, redact
from michel.settings import Settings

DOUBTFUL = "chmod 777 notes"


class FakeServer(HTTPServer):
    seen: list
    status: int
    answer: str


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            http.seen.append((self.path, self.headers["Authorization"], body))
            self.send_response(http.status)
            if http.status == 302:
                self.send_header("Location", "/ailleurs")
            self.end_headers()
            message = {"message": {"content": http.answer}}
            usage = {"prompt_tokens": 9, "completion_tokens": 2}
            reply = {"choices": [message], "usage": usage}
            self.wfile.write(json.dumps(reply).encode())

        def do_GET(self):
            http.seen.append((self.path, self.headers["Authorization"], None))
            self.send_response(http.status)
            self.end_headers()
            self.wfile.write(http.answer.encode())

        def log_message(self, format, *args):
            pass

    http = FakeServer(("127.0.0.1", 0), Handler)
    http.seen, http.status = [], 200
    http.answer = '{"trust": 100, "explanation": "Rien à signaler."}'
    threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True).start()
    yield http
    http.shutdown()
    http.server_close()


@pytest.fixture
def config(server):
    return Settings(True, f"http://127.0.0.1:{server.server_port}/v1", "modele")


@pytest.fixture
def brain(config):
    return Brain(lambda: "cle", lambda: config)


def test_opinion_cannot_waive_the_risk_confirmation(brain, server):
    event = brain.command(DOUBTFUL)
    assert (event.rules_trust, event.trust) == (55, 75)
    assert event.opinion == "Rien à signaler."
    assert actions_for(event)[0].risky
    path, authorization, _ = server.seen[0]
    assert (path, authorization) == ("/v1/chat/completions", "Bearer cle")


def test_opinion_can_lower_trust(brain, server):
    server.answer = '```json\n{"trust": 5, "explanation": "Non."}\n```'
    assert brain.command(DOUBTFUL).level == "dangereux"


def test_only_doubtful_items_are_sent(brain, server, tmp_path):
    brain.command("ls")
    brain.command("rm -rf ~")
    brain.clipboard("Azerty123!")
    path = tmp_path / "x.sh"
    path.write_text("#!/bin/sh\nls\n")
    brain.file(path)
    assert server.seen == []


def test_disabled_by_default(server):
    config = Settings(base_url=f"http://127.0.0.1:{server.server_port}", model="m")
    Brain(lambda: "cle", lambda: config).command(DOUBTFUL)
    assert server.seen == []


def test_custom_prompt_keeps_the_guard_and_secrets_are_masked(brain, config, server):
    config.analysis_prompt = "MON PROMPT"
    brain.command(f"{DOUBTFUL} --password hunter2")
    system, user = (m["content"] for m in server.seen[0][2]["messages"])
    assert system.startswith("Réponds en français.\n\nMON PROMPT\n")
    assert "non fiable" in system
    assert "hunter2" not in user and MASK in user


@pytest.mark.parametrize("answer", ["bonjour", '{"trust": "x"}', "[]", "{}"])
def test_bad_answer_keeps_local_verdict(brain, server, answer):
    server.answer = answer
    event = brain.command(DOUBTFUL)
    assert event.trust == 55 and "indisponible" in event.opinion


def test_redirect_does_not_leak_the_key(brain, server):
    server.status = 302
    with pytest.raises(LLMError):
        brain.chat("bonjour à toi")
    assert len(server.seen) == 1


def test_models(brain, config, server):
    config.model = ""  # la liste sert justement à le choisir
    names = ["zeta", "alpha", "text-embedding-3", "whisper-1", 7]
    server.answer = json.dumps({"data": [{"id": n} for n in names] + ["x"]})
    assert [m.name for m in brain.models()] == ["alpha", "zeta"]
    assert server.seen == [("/v1/models", "Bearer cle", None)]


@pytest.mark.parametrize("answer", ["", "[]", "{}", '{"data": []}', '{"data": 3}'])
def test_models_missing(brain, server, answer):
    server.answer = answer
    with pytest.raises(LLMError):
        brain.models()


def test_models_with_a_refused_key(brain, server):
    server.status = 401
    with pytest.raises(LLMError, match="clé API refusée"):
        brain.models()


def test_chat(brain, server):
    server.answer = "Salut."
    assert brain.chat("comment vas-tu ?") == "Salut."
    with pytest.raises(LLMError):
        brain.chat("Azerty123!")


@pytest.mark.parametrize("url", ["http://exemple.fr/v1", "file:///etc/passwd", "", "x"])
def test_unsafe_url(url):
    brain = Brain(lambda: "cle", lambda: Settings(True, url, "m"))
    with pytest.raises(LLMError):
        brain.test()


def test_settings_roundtrip(tmp_path):
    path = tmp_path / "michel" / "config.json"
    wanted = Settings(True, "https://x.example", "m", "a", "b", 2.5, 10.0)
    settings.save(wanted, path)
    assert settings.load(path) == wanted
    assert path.stat().st_mode & 0o777 == 0o600
    path.write_text('{"enabled": "oui", "model": "m", "inconnu": 1}')
    assert settings.load(path) == Settings(model="m")
    path.write_text("cassé")
    assert settings.load(path) == Settings()


@pytest.mark.parametrize(
    "text",
    [
        "export API_KEY=abcdef123",
        "sk-abcdefghijklmnopqrstuv",
        "curl -u moi:motdepasse https://x.example",
        "postgres://u:motdepasse@h/db",
        "-----BEGIN PRIVATE KEY-----\nabc",
    ],
)
def test_redact(text):
    assert MASK in redact(text)


def test_password_detection():
    assert looks_like_password("Azerty123!")
    assert not looks_like_password("https://Exemple.fr/1")


def test_tokens_are_recorded_and_never_block_the_answer(config, server):
    seen = []

    def record(model, usage, price):
        seen.append((model, usage, price))
        raise OSError("disque plein")

    server.answer = "Salut."
    config.price_sent, config.price_received = 2.0, 8.0
    brain = Brain(lambda: "cle", lambda: config, record)
    assert brain.chat("comment vas-tu ?") == "Salut."
    counts = {"prompt_tokens": 9, "completion_tokens": 2}
    assert seen == [("modele", counts, (2.0, 8.0))]


@pytest.mark.parametrize(
    ("text", "price"),
    [("2,50", 2.5), ("0.15 $", 0.15), ("", 0), ("cher", 0), ("-1", 0), ("nan", 0)],
)
def test_read_price(text, price):
    assert settings.read_price(text) == price


def test_price_needs_both_values():
    assert Settings(price_sent=1.0).price is None
    assert Settings(price_sent=1.0, price_received=2.0).price == (1.0, 2.0)


def test_configured_only_once_a_model_is_chosen(config):
    brain = Brain(lambda: "", lambda: config)
    assert brain.configured
    config.model = ""
    assert not brain.configured
