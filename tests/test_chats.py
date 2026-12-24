import json
import time

from michel.chats import ME, MICHEL, Chat, Chats
from michel.llm import Reply
from michel.models import Spent
from michel.platforms import system
from michel.redact import MASK

MESSAGES = (
    {"role": "system", "content": "prompt"},
    {"role": "user", "content": "question"},
    {"role": "assistant", "content": "réponse"},
)


def talk(text: str) -> Chat:
    chat = Chat()
    chat.add(ME, "", text)
    chat.add(MICHEL, "", "réponse", Spent("m", 5, 2, None, 1.5))
    chat.add(MICHEL, "", "suite", Spent("m", 5, 2, 0.01, 1.5))
    return chat


def test_conversation_comes_back(tmp_path):
    chats = Chats(tmp_path / "chats")
    chat = talk("combien  de\nplace ?")
    chat.add(MICHEL, "Verdict", "", badges=[("success", "Confiance 90/100", "")])
    chat.remember(Reply("question", "", "df -h", messages=MESSAGES))
    chats.save(chat)
    [found] = chats.all()
    assert (found, found.title) == (chat, "combien de place ?")
    assert found.reply is not None
    assert (found.reply.question, found.reply.command) == ("question", "df -h")
    assert found.reply.messages[1:] == MESSAGES[1:]
    [path] = chats.folder.iterdir()
    if system().posix_shell:
        assert path.stat().st_mode & 0o777 == 0o600
    assert "prompt" not in path.read_text(encoding="utf-8")


def test_secrets_are_not_written(tmp_path):
    chats = Chats(tmp_path)
    chat = talk("mysql --password hunter2")
    chat.add(ME, "", "Azerty123!")
    chats.save(chat)
    [path] = tmp_path.iterdir()
    text = path.read_text(encoding="utf-8")
    assert MASK in text and "hunter2" not in text and "Azerty123!" not in text


def test_newest_first_then_delete(tmp_path):
    chats = Chats(tmp_path)
    old, new = talk("ancienne"), talk("nouvelle")
    chats.save(old)
    chats.save(new)
    assert [c.title for c in chats.all()] == ["nouvelle", "ancienne"]
    chats.save(old)
    assert [c.title for c in chats.all()] == ["ancienne", "nouvelle"]
    chats.delete(old)
    assert chats.all() == [new]
    chats.clear()
    assert list(tmp_path.iterdir()) == []


def test_messages_are_timestamped_and_old_files_still_open(tmp_path):
    chats = Chats(tmp_path)
    start = time.time()
    chat = talk("question")
    assert start <= chat.lines[0].when <= chat.lines[1].when <= time.time()
    chats.save(chat)
    path = tmp_path / f"{chat.id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(
        json.dumps({**data, "lines": [["moi", "", "ancienne"]]}), encoding="utf-8"
    )
    [old] = chats.all()
    assert (old.title, old.lines[0].when) == ("ancienne", 0)
    for when in (1e30, float("nan"), "hier"):
        line = {**data["lines"][0], "when": when}
        path.write_text(json.dumps({**data, "lines": [line]}), encoding="utf-8")
        assert chats.all() == []


def test_empty_or_damaged_files(tmp_path):
    chats = Chats(tmp_path)
    chats.save(Chat())
    assert list(tmp_path.iterdir()) == []
    for number, data in enumerate(("cassé", "[]", "{}", '{"lines": 3}')):
        (tmp_path / f"{number}.json").write_text(data, encoding="utf-8")
    chat = talk("bonne")
    chats.save(chat)
    data = json.loads((tmp_path / f"{chat.id}.json").read_text(encoding="utf-8"))
    (tmp_path / "x.json").write_text(
        json.dumps({**data, "memory": [3]}), encoding="utf-8"
    )
    assert [c.title for c in chats.all()] == ["bonne"]


def test_total_of_a_conversation():
    total = talk("question").total
    assert (total.requests, total.sent, total.received) == (2, 10, 4)
    assert (total.priced, total.cost, total.unknown) == (1, 0.01, 0)
