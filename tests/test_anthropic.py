import json

import pytest

from michel import anthropic, vision
from michel.llm import Brain, LLMError
from michel.providers import CHATTING, HEARING, find
from michel.vision import Picture


def event(kind, **fields):
    return json.dumps({"type": kind, **fields})


def piece(text, kind="text_delta"):
    return event("content_block_delta", index=0, delta={"type": kind, "text": text})


START = event(
    "message_start",
    message={"model": "exact-1", "usage": {"input_tokens": 9, "output_tokens": 1}},
)
STOP = event("message_stop")


def end(reason="end_turn"):
    delta = {"stop_reason": reason}
    return event("message_delta", delta=delta, usage={"output_tokens": 7})


@pytest.fixture
def heads(monkeypatch):
    """Le serveur de test joue Anthropic. Donne les en-têtes de chaque appel."""
    seen = []
    build = anthropic._headers
    monkeypatch.setattr(anthropic, "HOST", "127.0.0.1")
    monkeypatch.setattr(
        anthropic, "_headers", lambda key: seen.append(build(key)) or build(key)
    )
    return seen


@pytest.fixture
def brain(heads, config, server):
    server.events = [START, event("ping"), piece("Bon"), piece("jour"), end(), STOP]
    return Brain(lambda *_: "cle", lambda: config)


def test_only_the_address_of_anthropic_speaks_it():
    provider = find("https://api.anthropic.com/v1", CHATTING)
    assert provider and provider not in HEARING
    assert anthropic.speaks(provider.address)
    for other in (
        "https://api.openai.com/v1",
        "https://api.anthropic.com.pirate.exemple/v1",
        "https://pirate.exemple/api.anthropic.com",
        "",
        "http://[",
    ):
        assert not anthropic.speaks(other)


def test_chat_is_translated(brain, server, heads):
    shown = []
    reply = brain.chat("comment vas-tu ?", None, lambda t: shown.append(t) or True)
    assert (reply.text, shown) == ("Bonjour", ["Bon", "Bonjour"])
    assert (reply.spent.model, reply.spent.sent, reply.spent.received) == (
        "exact-1",
        9,
        7,
    )
    path, bearer, body = server.seen[0]
    assert (path, bearer) == ("/v1/messages", None)
    assert heads == [{"anthropic-version": "2026-10-21", "x-api-key": "cle"}]
    assert set(body) == {"model", "max_tokens", "messages", "stream", "system"}
    assert [m["role"] for m in body["messages"]] == ["user"]
    assert "Michel" in body["system"]


def test_the_key_really_leaves_in_its_own_header(config, server, monkeypatch):
    monkeypatch.setattr(anthropic, "HOST", "127.0.0.1")
    server.answer = '{"data": [{"id": "m"}]}'
    got = []
    handler = server.RequestHandlerClass
    do_get = handler.do_GET
    monkeypatch.setattr(
        handler, "do_GET", lambda self: got.append(dict(self.headers)) or do_get(self)
    )
    Brain(lambda *_: "cle", lambda: config).models()
    names = {name.lower(): value for name, value in got[0].items()}
    assert names["x-api-key"] == "cle" and "authorization" not in names
    assert names["anthropic-version"] == "2026-10-21"


def test_the_whole_conversation_is_sent_again(brain, server):
    first = brain.chat("un ?")
    brain.chat("deux ?", first)
    talk = server.seen[1][2]["messages"]
    assert [m["role"] for m in talk] == ["user", "assistant", "user"]


def test_opinion(brain, server):
    server.events = [START, piece('{"trust": 5, "expl'), piece('anation": "Non."}')]
    server.events += [end(), STOP]
    assert brain.command("chmod 777 notes").opinion == "Non."


def test_a_command_is_never_shown_in_pieces(brain, server):
    server.events = [START, piece('{"command": "ls"'), piece(', "reason": "r"}'), end()]
    shown = []
    reply = brain.chat("liste", None, lambda t: shown.append(t) or True)
    assert reply.command == "ls" and shown == []


def test_pictures_are_translated():
    picture = Picture(b"abc", 1, 1)
    messages = [
        {"role": "system", "content": ""},
        {"role": "user", "content": vision.content("regarde", picture)},
        {"role": "assistant", "content": ""},
    ]
    body = anthropic._body("m", messages)
    assert "system" not in body
    [message] = body["messages"]
    source = {"type": "base64", "media_type": "image/png", "data": "YWJj"}
    assert message["content"] == [
        {"type": "text", "text": "regarde"},
        {"type": "image", "source": source},
    ]


@pytest.mark.parametrize(
    ("events", "reason"),
    [
        ([START, piece("Je"), end("refusal"), STOP], "refusé"),
        ([START, end("max_tokens"), STOP], "coupée"),
        ([START, piece("Bon")], "coupée"),
        ([START, event("error", error={"message": "Overloaded"})], "Overloaded"),
        ([START, event("error")], "échoué"),
        (["[]"], "inattendue"),
    ],
)
def test_failures_are_explained(brain, server, events, reason):
    server.events = events
    with pytest.raises(LLMError, match=reason):
        brain.chat("comment vas-tu ?")


def test_a_long_answer_is_kept_and_thinking_is_not_shown(brain, server):
    thought = event(
        "content_block_delta", delta={"type": "thinking_delta", "thinking": "hum"}
    )
    server.events = [START, thought, piece("Long"), end("max_tokens"), STOP]
    assert brain.chat("comment vas-tu ?").text == "Long"


def test_nobody_waits_for_the_rest(brain):
    assert brain.chat("un ?", None, lambda _text: False).text == "Bon"


def test_models(brain, server, config):
    entries = [
        {
            "id": "vieux",
            "created_at": "2024-01-02T00:00:00Z",
            "display_name": "Vieux",
        },
        {
            "id": "neuf",
            "created_at": "2026-01-02T00:00:00Z",
            "display_name": "Neuf",
            "max_input_tokens": 1_000_000,
            "capabilities": {"image_input": {"supported": True}},
        },
        {"id": "nu", "created_at": None, "capabilities": None},
        {"display_name": "sans nom"},
        "x",
    ]
    server.answer = json.dumps({"data": entries})
    new, old, bare = brain.models()
    assert (new.name, new.description, new.sees) == ("neuf", "Neuf", True)
    assert "2026" in new.facts and "tokens" in new.facts
    assert (old.name, old.sees, bare.name) == ("vieux", None, "nu")
    assert server.seen[0][0] == "/v1/models?limit=1000"
    config.model = "neuf"
    assert brain.sight() is True


def test_a_refused_key(brain, server):
    server.status = 401
    for use in (brain.models, brain.test):
        with pytest.raises(LLMError, match="clé API refusée"):
            use()
