import pytest

from services.commands.base import BaseCommand


def test_dummy_command():
    class DummyCommand(BaseCommand):
        def __init__(self):
            super().__init__("dummy")
            self.parser.add_argument("--release", action="store_true")

        def handle(self, params):
            return params

    obj = DummyCommand()
    res = obj(raw="/dummy --release")
    assert res == {"release": True}
    with pytest.raises(ValueError):
        obj(raw="/dd")

    res = obj(raw="/dummy --no-a-params")
    assert "usage: " in res
