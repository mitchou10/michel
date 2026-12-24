import json
import tomllib
from pathlib import Path

import pytest

from michel import __version__
from michel.cli import main

ROOT = Path(__file__).parent.parent


def test_the_displayed_version_is_the_released_one():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert __version__ == project["project"]["version"]


@pytest.mark.parametrize("suffix", ["", "-rc"])
def test_each_release_rewrites_the_displayed_version(suffix):
    name = f".github/releases/release-please-config{suffix}.json"
    package = json.loads((ROOT / name).read_text(encoding="utf-8"))["packages"]["."]
    assert "michel/__init__.py" in package["extra-files"]
    source = (ROOT / "michel/__init__.py").read_text(encoding="utf-8")
    line = next(x for x in source.splitlines() if x.startswith("__version__"))
    assert line.endswith("# x-release-please-version")


def test_version_option(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out == f"Michel {__version__}\n"
