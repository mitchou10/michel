from michel.demo import EVENTS
from michel.models import Event
from michel.notify import message
from michel.render import clean, detail, listing


def test_levels():
    assert [e.level for e in EVENTS] == [
        "probablement légitime",
        "dangereux",
        "douteux",
    ]


def test_hostile_content_cannot_drive_the_terminal():
    assert "\033" not in clean("\033[2Jok\u202e")
    event = Event(9, "00:00", "commande", "x\r\033[2K", 10, ("\033]0;t\a",))
    for output in (detail(event), listing([event])):
        assert "\033" not in output and "\r" not in output


def test_detail_shows_score_and_reasons():
    output = detail(EVENTS[1])
    assert "10/100" in output and "IP brute" in output


def test_notification_body_is_escaped():
    event = Event(9, "00:00", "commande", "x", 10, ("<b>sûr</b>",))
    assert "<b>" not in message(event)[1]
