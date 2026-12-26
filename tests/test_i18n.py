import json
import re
from datetime import date

import pytest
import translate

from michel import i18n, settings
from michel.i18n import LOCALES, available, day, number, set_language, t
from michel.intent import understand

CODES = sorted(path.stem for path in LOCALES.glob("*.json"))


@pytest.fixture(autouse=True)
def french():
    yield
    set_language("fr")


@pytest.mark.parametrize("code", CODES)
def test_every_text_is_translated(code):
    data = json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8"))
    assert translate.problems(data) == []


@pytest.mark.parametrize("code", CODES)
def test_words_suggested_by_the_help_are_understood(code, commands):
    set_language(code)
    [text] = [x for x in translate.texts() if "« historique »" in x]
    words = re.findall(r"[«“]\s?(.+?)\s?[»”]", t(text))
    names = [understand(word)[0] for word in words]
    assert names == ["clipboard", "processes", "usage", "chats", "settings"]


def test_english():
    assert set_language("en") == "en"
    assert t("{n} appels", n=3) == "3 calls"
    assert (number(1234.5, 2), day(date(2026, 3, 9))) == ("1,234.50", "Mar 09")
    assert number(1.5, 4, trim=True) == "1.5" and number(1000, trim=True) == "1,000"


def test_french():
    assert (number(1234.5, 2), day(date(2026, 3, 9))) == ("1 234,50", "09/03")


def test_system_language(monkeypatch):
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LC_MESSAGES", raising=False)
    for name, code in (("fr_FR.UTF-8", "fr"), ("en_GB.UTF-8", "en"), ("C", "en")):
        monkeypatch.setenv("LANG", name)
        assert set_language("") == set_language("zz") == code


def test_new_language_is_one_file(tmp_path, monkeypatch):
    (tmp_path / "en.json").write_text(
        (LOCALES / "en.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    path = tmp_path / "es.json"
    translate.update(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data |= {"_name": "Español", "Refuser": "Rechazar", "{n} appels": "{x} llamadas"}
    path.write_text(json.dumps(data), encoding="utf-8")
    translate.update(path)  # garde ce qui est déjà traduit
    monkeypatch.setattr(i18n, "LOCALES", tmp_path)
    assert available()["es"] == "Español"
    set_language("es")
    assert t("Refuser") == "Rechazar"
    assert t("Autoriser") == "Allow"  # pas encore traduit
    assert t("{n} appels", n=2) == "2 appels"  # traduction mal écrite


def test_broken_file_is_ignored(tmp_path, monkeypatch):
    (tmp_path / "es.json").write_text("{cassé", encoding="utf-8")
    monkeypatch.setattr(i18n, "LOCALES", tmp_path)
    set_language("es")
    assert t("Refuser") == "Refuser"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello Michel!", ("hello", "")),
        ("check my clipboard", ("clipboard", "")),
        ("is ls -la safe?", ("command", "ls -la")),
        ("check ls safe", ("command", "ls safe")),  # « safe » est un argument
        ("réglages", ("settings", "")),
    ],
)
def test_english_in_the_bar(text, expected, commands):
    set_language("en")
    assert understand(text) == expected


def test_previous_default_prompts_follow_the_language(tmp_path):
    path = tmp_path / "config.json"
    old = (
        "Tu es Michel, un assistant de bureau sous Linux, attentif à la sécurité. "
        "Réponds en français, simplement, en trois phrases au plus."
    )
    path.write_text(
        json.dumps({"chat_prompt": old, "analysis_prompt": "à moi"}), encoding="utf-8"
    )
    found = settings.load(path)
    assert found.analysis_prompt == "à moi"
    assert found.chat_prompt == settings.CHAT_PROMPT
