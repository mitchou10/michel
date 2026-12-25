from datetime import date

import pytest

from michel.platforms import system
from michel.usage import Total, Usage, duration, footprint, ticks

TODAY = date(2026, 3, 10)


@pytest.fixture
def usage(tmp_path):
    return Usage(tmp_path / "michel" / "usage.json")


def test_totals_by_period_and_model(usage):
    usage.record("a", {"prompt_tokens": 100, "completion_tokens": 10}, None, TODAY)
    usage.record("a", {"prompt_tokens": 1, "completion_tokens": 1}, None, TODAY)
    usage.record(
        "b", {"prompt_tokens": 500, "completion_tokens": 0}, None, date(2026, 3, 4)
    )
    usage.record(
        "b", {"prompt_tokens": 7, "completion_tokens": 0}, None, date(2026, 3, 3)
    )
    assert usage.total(1, TODAY) == Total(2, 101, 11)
    assert usage.total(7, TODAY).tokens == 612
    assert usage.total().tokens == 619
    assert list(usage.by_model(7, TODAY)) == ["b", "a"]
    if system().posix_shell:
        assert usage.path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("field", [None, [], {}, {"prompt_tokens": "12"}])
def test_missing_count_is_reported(usage, field):
    usage.record("a", field, TODAY)
    assert usage.total() == Total(requests=1, unknown=1)


@pytest.mark.parametrize("text", ["cassé", "[]", '{"2026-03-10": 3}'])
def test_unreadable_file(usage, text):
    usage.path.parent.mkdir()
    usage.path.write_text(text, encoding="utf-8")
    assert usage.total() == Total()


@pytest.mark.linux
def test_footprint(tmp_path):
    (tmp_path / "x").write_bytes(b"0" * 1000)
    own = footprint(tmp_path)
    assert own.disk == 1000 and own.memory > 1024**2 and own.cpu >= 0


def test_duration():
    assert duration(30) == "moins d'une minute"
    assert duration(3 * 3600 + 5 * 60) == "3 h 05"
    assert duration(2 * 86400 + 4 * 3600) == "2 j 04 h"


def test_cost_from_price_or_service(usage):
    counts = {"prompt_tokens": 1_000_000, "completion_tokens": 500_000}
    usage.record("a", counts, (2.0, 8.0), TODAY)
    assert usage.total().cost == 6
    usage.record("a", {**counts, "cost": 1.5}, (2.0, 8.0), TODAY)  # le service prime
    usage.record("a", counts, None, TODAY)
    total = usage.total()
    assert (total.requests, total.priced, total.cost) == (3, 2, 7.5)


@pytest.mark.parametrize("cost", ["1", True, -1, float("nan"), float("inf")])
def test_strange_cost_is_ignored(usage, cost):
    usage.record("a", {"prompt_tokens": 1, "cost": cost})
    assert (usage.total().priced, usage.total().cost) == (0, 0)


def test_older_file_without_cost(usage):
    usage.path.parent.mkdir()
    old = '{"2026-03-10": {"a": {"requests": 1, "sent": 5, "received": 1}}}'
    usage.path.write_text(old, encoding="utf-8")
    assert usage.total() == Total(1, 5, 1)


def test_by_day_keeps_empty_days(usage):
    usage.record("a", {"prompt_tokens": 5}, None, TODAY)
    usage.record("b", {"prompt_tokens": 2}, None, date(2026, 3, 8))
    days = usage.by_day(3, TODAY)
    assert [(day.day, total.tokens) for day, total in days] == [(8, 2), (9, 0), (10, 5)]


@pytest.mark.parametrize("top", [0, 1, 2, 7, 99, 100, 101, 22519, 3_000_000])
def test_ticks_cover_the_data(top):
    marks = ticks(top)
    assert marks[0] == 0 and marks[-1] >= top and 2 <= len(marks) <= 5
    assert all(mark == int(mark) for mark in marks)


def test_ticks_for_small_costs():
    assert ticks(0.05, whole=False) == [0, 0.02, 0.04, 0.06]


def test_speech_recognition_uses_other_names(usage):
    usage.record("a", {"type": "tokens", "input_tokens": 14, "output_tokens": 4})
    usage.record("a", {"type": "duration", "seconds": 9})
    total = usage.total()
    assert (total.sent, total.received, total.unknown) == (14, 4, 1)
