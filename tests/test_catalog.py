import pytest

from michel.catalog import read_models


def read(**fields):
    [model] = read_models({"data": [{"id": "m", **fields}]})
    return model


def test_openai_fields():
    assert read(created=1750000000, owned_by="x").facts == "créé le 15/06/2025 · par x"


def test_richer_service():
    model = read(
        context_length=128000,
        pricing={"prompt": "0.0000025", "completion": "0.00001"},
        description="Un  modèle\nutile",
    )
    assert "128 000 tokens" in model.facts
    assert "2,50 $ envoyé, 10,00 $ reçu" in model.facts
    assert model.description == "Un modèle utile"


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"created": "hier", "owned_by": 3, "context_length": None, "description": []},
        {"created": -1, "pricing": {"prompt": "-1", "completion": "-1"}},
        {"created": float("inf"), "context_length": float("nan"), "pricing": "cher"},
    ],
)
def test_missing_or_strange_fields_show_nothing(fields):
    model = read(**fields)
    assert (model.facts, model.description) == ("", "")


def test_newest_first():
    rows = [{"id": "b"}, {"id": "a"}, {"id": "vieux", "created": 1}]
    rows.append({"id": "neuf", "created": 2})
    names = [m.name for m in read_models({"data": rows})]
    assert names == ["neuf", "vieux", "a", "b"]


def test_declared_abilities_win_over_the_name():
    rows = [
        {"id": "embed-chat", "capabilities": {"completion_chat": True}},
        {"id": "muet", "capabilities": {"completion_chat": False}},
        {"id": "peintre", "architecture": {"output_modalities": ["image"]}},
        {"id": "text-embedding-3"},
    ]
    assert [m.name for m in read_models({"data": rows})] == ["embed-chat"]
