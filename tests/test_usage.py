from datetime import date

import pytest

from michel.usage import Total, Usage, duration, footprint

TODAY = date(2026, 3, 10)


@pytest.fixture
def usage(tmp_path):
    return Usage(tmp_path / "michel" / "usage.json")


def test_totals_by_period_and_model(usage):
    usage.record("a", {"prompt_tokens": 100, "completion_tokens": 10}, TODAY)
    usage.record("a", {"prompt_tokens": 1, "completion_tokens": 1}, TODAY)
    usage.record("b", {"prompt_tokens": 500, "completion_tokens": 0}, date(2026, 3, 4))
    usage.record("b", {"prompt_tokens": 7, "completion_tokens": 0}, date(2026, 3, 3))
    assert usage.total(1, TODAY) == Total(2, 101, 11)
    assert usage.total(7, TODAY).tokens == 612
    assert usage.total().tokens == 619
    assert list(usage.by_model(7, TODAY)) == ["b", "a"]
    assert usage.path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("field", [None, [], {}, {"prompt_tokens": "12"}])
def test_missing_count_is_reported(usage, field):
    usage.record("a", field, TODAY)
    assert usage.total() == Total(requests=1, unknown=1)


@pytest.mark.parametrize("text", ["cassé", "[]", '{"2026-03-10": 3}'])
def test_unreadable_file(usage, text):
    usage.path.parent.mkdir()
    usage.path.write_text(text)
    assert usage.total() == Total()


def test_footprint(tmp_path):
    (tmp_path / "x").write_bytes(b"0" * 1000)
    own = footprint(tmp_path)
    assert own.disk == 1000 and own.memory > 1024**2 and own.cpu >= 0


def test_duration():
    assert duration(30) == "moins d'une minute"
    assert duration(3 * 3600 + 5 * 60) == "3 h 05"
    assert duration(2 * 86400 + 4 * 3600) == "2 j 04 h"
