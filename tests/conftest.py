"""Les essais propres à un système n'ont pas de sens ailleurs."""

import json
import shutil
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
from typing import Any

import pytest

from michel.platforms import system
from michel.settings import Settings

# Ils lisent /proc, les paquets Ubuntu, des droits POSIX ou des chemins Unix.
_LINUX_ONLY = [
    "test_activity.py",
    "test_launcher.py",
    "test_origin.py",
    "test_processes.py",
    "test_provenance.py",
]
collect_ignore = [] if system().name == "Linux" else list(_LINUX_ONLY)
if not system().posix_shell:
    collect_ignore += ["test_actions.py", "test_reading.py"]


def pytest_configure(config):
    config.addinivalue_line("markers", "linux: essai propre à Linux")
    config.addinivalue_line("markers", "posix: essai propre à Linux et macOS")
    config.addinivalue_line("markers", "macos: essai qui demande un vrai Mac")


def pytest_collection_modifyitems(items):
    missing = set()
    if system().name != "Linux":
        missing.add("linux")
    if sys.platform != "darwin":
        missing.add("macos")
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


@pytest.fixture
def silence():
    """Un son de tant de secondes, au format WAV, sans aucun bruit."""

    def make(seconds: float) -> bytes:
        file = BytesIO()
        with wave.open(file, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(24000)
            out.writeframes(bytes(round(seconds * 24000) * 2))
        return file.getvalue()

    return make


class FakeServer(HTTPServer):
    seen: list
    status: int
    answer: str
    events: list
    sound: bytes  # répondu à la place du texte
    heads: list  # tous les en-têtes reçus


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        def body(self) -> Any:
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            kind = self.headers["Content-Type"]
            if kind.startswith("multipart/"):  # tel que le lit le module `email`
                return f"Content-Type: {kind}\r\n\r\n".encode() + raw
            return json.loads(raw)

        def do_POST(self):
            body = self.body()
            http.seen.append((self.path, self.headers["Authorization"], body))
            http.heads.append(dict(self.headers))
            self.send_response(http.status)
            if http.status == 302:
                self.send_header("Location", "/ailleurs")
            self.end_headers()
            if http.sound:
                self.wfile.write(http.sound)
                return
            if isinstance(body, bytes):
                self.wfile.write(http.answer.encode())
                return
            message = {"message": {"content": http.answer}}
            usage: dict = {"prompt_tokens": 9, "completion_tokens": 2}
            if http.events and body.get("stream"):
                for event in http.events:
                    self.wfile.write(f"data: {event}\n\n".encode())
                return
            reply = {"choices": [message], "usage": usage}
            self.wfile.write(json.dumps(reply).encode())

        def do_GET(self):
            http.seen.append((self.path, self.headers["Authorization"], None))
            http.heads.append(dict(self.headers))
            self.send_response(http.status)
            self.end_headers()
            self.wfile.write(http.answer.encode())

        def log_message(self, format, *args):
            pass

    http = FakeServer(("127.0.0.1", 0), Handler)
    http.seen, http.status, http.events = [], 200, []
    http.sound, http.heads = b"", []
    http.answer = '{"trust": 100, "explanation": "Rien à signaler."}'
    threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True).start()
    yield http
    http.shutdown()
    http.server_close()


@pytest.fixture
def config(server):
    return Settings(True, f"http://127.0.0.1:{server.server_port}/v1", "modele")
