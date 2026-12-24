from pathlib import Path

import pytest

launcher = pytest.importorskip("michel.platforms.linux.launcher")
startup = pytest.importorskip("michel.platforms.linux.startup")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    return tmp_path


def test_nothing_is_added_by_changing_the_icon(home):
    launcher.set_icon(Path("/x.svg"))
    assert not launcher.installed() and not list(home.iterdir())


def test_add_then_change_then_remove(home):
    launcher.add()
    assert launcher.DEFAULT_ICON.is_file()
    assert f"\nIcon={launcher.DEFAULT_ICON}\n" in launcher.path().read_text(
        encoding="utf-8"
    )
    edited = launcher.path().read_text(encoding="utf-8") + "Keywords=perso;\n"
    launcher.path().write_text(edited, encoding="utf-8")
    launcher.set_icon(Path(r"/a\1 b.png"))
    text = launcher.path().read_text(encoding="utf-8")
    assert "\nIcon=/a\\1 b.png\n" in text and "Keywords=perso;" in text
    assert text.count("Icon=") == 1
    launcher.remove()
    launcher.remove()
    assert not launcher.installed()


def test_gsettings_list():
    assert startup.parse_list("@as []") == []
    assert startup.parse_list("['/a/', '/b/']") == ["/a/", "/b/"]
