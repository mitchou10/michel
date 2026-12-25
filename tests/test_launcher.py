from pathlib import Path

import pytest

from michel.platforms.linux import place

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


@pytest.fixture
def packaged(monkeypatch):
    monkeypatch.setattr(place, "ROOT", Path("/usr/share/michel"))


def test_the_package_has_its_own_launcher(home, packaged):
    assert not launcher.offered()
    launcher.set_icon(launcher.DEFAULT_ICON)
    assert not launcher.installed()
    launcher.set_icon(Path("/x.svg"))  # celui du paquet ne peut pas être modifié
    text = launcher.path().read_text(encoding="utf-8")
    assert "\nExec=/usr/bin/michel\nTryExec=/usr/bin/michel\nIcon=/x.svg\n" in text
    assert "python3" not in text and launcher.offered()


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    """Les raccourcis du bureau, en mémoire : ceux de la vraie session restent là."""
    known = {"custom-keybindings": "['/perso/']"}

    def gsettings(verb, *args):
        if verb == "get":
            return known[args[-1]]
        if verb == "set":
            known[args[-2]] = args[-1]
        return ""

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(startup, "_gsettings", gsettings)
    return known


def test_startup_is_added_then_removed(desktop, monkeypatch):
    assert not startup.installed()
    startup.install()
    assert startup.installed() and "python3" in startup._autostart().read_text(
        encoding="utf-8"
    )
    assert len(startup.parse_list(desktop["custom-keybindings"])) == 3
    # Installé depuis le projet, puis par le paquet : à refaire.
    monkeypatch.setattr(place, "ROOT", Path("/usr/share/michel"))
    assert not startup.installed()
    startup.install()
    assert "\nExec=/usr/bin/michel --background\nTryExec=" in (
        startup._autostart().read_text(encoding="utf-8")
    )
    assert "exec /usr/bin/michel --" in desktop["command"]
    startup.uninstall()
    assert not startup.installed()
    assert startup.parse_list(desktop["custom-keybindings"]) == ["/perso/"]


def test_gsettings_list():
    assert startup.parse_list("@as []") == []
    assert startup.parse_list("['/a/', '/b/']") == ["/a/", "/b/"]
