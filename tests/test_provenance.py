import os

import pytest

from michel import provenance
from michel.analysis import analyse_file, file_alert


@pytest.fixture
def noted(tmp_path, monkeypatch):
    """Un fichier dont le navigateur a noté l'adresse."""
    path = tmp_path / "x.txt"
    path.write_text("bonjour", encoding="utf-8")

    def note(url):
        values = {(path, "user.xdg.origin.url"): url.encode()}
        monkeypatch.setattr(os, "getxattr", lambda p, name: values[p, name])
        return path

    return note


def test_site_without_the_private_part(noted):
    event = analyse_file(noted("https://example.org/a?token=secret"))
    assert event.site == "example.org" and event.level == "inconnu"
    assert "secret" not in repr(event)


def test_suspicious_address_counts(noted):
    path = noted("http://203.0.113.5/a")
    event = file_alert(path)
    assert event and event.level == "douteux" and "IP brute" in event.reasons[0]


def test_nothing_noted(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("bonjour", encoding="utf-8")
    assert provenance.address(path) == "" and analyse_file(path).site == ""


def test_only_suspicious_files_alert(tmp_path):
    path = tmp_path / "photo.jpg"
    path.write_bytes(b"\xff\xd8\xff")
    assert file_alert(path) is None
    path.write_bytes(b"\x7fELF")
    alert = file_alert(path)
    assert alert and alert.level == "dangereux" and alert.digest
