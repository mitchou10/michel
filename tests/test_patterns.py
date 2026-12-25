"""Motifs en morceaux : même sens qu'une expression ordinaire, sans la lenteur."""

import time

import pytest

from michel import rules
from michel.patterns import Pattern


@pytest.mark.parametrize(
    ("source", "text", "found"),
    [
        ("a…b", "a x b", True),
        ("a…b", "a\nb", False),
        ("a…b", "a\na b", True),
        ("a¶b", "a\nb", True),
        ("a‹;›b", "a;b", False),
        ("a‹;›b", "a;a b", True),
        ("a‹|›\\|b", "a|b", True),
        ("a‹|›\\|b", "a|x|b", False),
        ("a…b…c", "a c b", False),
        ("a…b…c", "b\na b c", True),
        ("a…b", "b a", False),
    ],
)
def test_parts(source, text, found):
    assert Pattern(source).search(text) is found


@pytest.mark.parametrize(
    "piece",
    [
        "curl ",
        "|/",
        "; sudo -",
        "base64 -d ",
        "nc ",
        "rm ",
        "rm -r ",
        "dd ",
        ".netrc ",
        ">a",
        "chmod -",
        "systemctl stop ",
    ],
)
def test_crafted_text_stays_fast(piece):
    """Un fichier piégé ne doit pas bloquer Michel."""
    start = time.monotonic()
    rules.check_text(piece * (100_000 // len(piece)))
    assert time.monotonic() - start < 5


def test_rm_options_after_the_folder():
    assert any("supprime" in reason for _, reason in rules.check_text("rm -f / -r"))
