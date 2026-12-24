import pytest

from michel.i18n import set_language
from michel.slash import COMMANDS, parse, suggest


@pytest.fixture(autouse=True)
def french():
    yield
    set_language("fr")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("/usage", ("usage", "")),
        ("/Modèle  gpt mini ", ("model", "gpt mini")),
        ("/model x", ("model", "x")),
        ("/mod", ("model", "")),
        ("/hi", ("history", "")),
        ("/h", None),  # /historique ou /help
        ("/", None),
        ("/xyz", None),
        ("/etc/passwd", None),
        ("/usage/x", None),
        ("usage", None),
    ],
)
def test_parse(text, expected):
    assert parse(text) == expected


def test_suggestions():
    assert len(suggest("/")) == len(COMMANDS)
    assert [key for key, _, _ in suggest("/re")] == ["settings"]
    assert suggest("/modele x") == suggest("/etc/") == suggest("") == []


@pytest.mark.parametrize("code", ["fr", "en"])
def test_every_command_is_reachable(code):
    set_language(code)
    for key, name, _ in suggest("/"):
        assert parse(name) == parse(f"/{key}") == (key, "")
