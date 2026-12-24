"""Les essais propres à un système n'ont pas de sens ailleurs."""

import shutil

import pytest

from michel.platforms import system

# Ils lisent /proc, les paquets Ubuntu, des droits POSIX ou des chemins Unix.
_LINUX_ONLY = [
    "test_actions.py",
    "test_activity.py",
    "test_launcher.py",
    "test_origin.py",
    "test_processes.py",
    "test_provenance.py",
    "test_reading.py",
]
collect_ignore = [] if system().name == "Linux" else _LINUX_ONLY


def pytest_configure(config):
    config.addinivalue_line("markers", "linux: essai propre à Linux")
    config.addinivalue_line("markers", "posix: essai propre à Linux et macOS")


def pytest_collection_modifyitems(items):
    missing = set()
    if system().name != "Linux":
        missing.add("linux")
    if not system().posix_shell:
        missing.add("posix")
    for item in items:
        for name in missing:
            if item.get_closest_marker(name):
                item.add_marker(pytest.mark.skip(reason=f"propre à {name}"))


@pytest.fixture
def commands(monkeypatch):
    """Les mêmes commandes installées sur toutes les machines de test."""
    known = {"ls", "sudo"}
    monkeypatch.setattr(
        shutil, "which", lambda name: f"/usr/bin/{name}" if name in known else None
    )
