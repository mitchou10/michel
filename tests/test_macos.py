"""macOS : la lecture des réponses est essayée partout, le reste sur un vrai Mac."""

import ctypes
import errno
import os
import plistlib
import struct
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from pathlib import Path
from typing import Any

import pytest

from michel import platforms, provenance, rules
from michel.actions import Gate, actions_for
from michel.activity import Socket
from michel.analysis import analyse_command, analyse_file
from michel.origin import Origin, script
from michel.platforms.base import VOICE_KEY
from michel.platforms.macos import (
    MacOS,
    alerts,
    capture,
    downloads,
    keychain,
    microphone,
    objc,
    pasteboard,
    player,
    proc,
    signatures,
    speaker,
    windows,
)
from michel.processes import scan
from michel.reading import Refused, read, sensitive

pytestmark = pytest.mark.posix


@pytest.fixture
def mac(monkeypatch):
    system = MacOS()
    monkeypatch.setattr(platforms, "_system", system)
    return system


# Règles


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("xattr -d com.apple.quarantine ~/Downloads/x.app", "contrôle de macOS"),
        ("xattr -r -d com.apple.quarantine x.app", "contrôle de macOS"),
        ("xattr -cr x.app", "contrôle de macOS"),
        ("sudo spctl --master-disable", "protection"),
        ("csrutil disable", "protection"),
        ("security dump-keychain -d", "Trousseau"),
        ("security find-generic-password -s Chrome -w", "Trousseau"),
        ("osascript -e 'display dialog \"Code\" with hidden answer'", "fausse demande"),
        ("osascript -e 'do shell script \"id\"'", "AppleScript"),
        ("curl -s https://x.example/a | osascript", "internet"),
        ("echo aGk= | base64 -D | bash", "masqué"),
        ("cp x.plist ~/Library/LaunchAgents/", "relancer"),
        ("cp x.plist ~/Library/LaunchAgents", "relancer"),
        ("echo x > ~/Library/LaunchAgents/x.plist", "relancer"),
        ("launchctl load x.plist", "relancer"),
        ("dd if=a.iso of=/dev/rdisk2", "disque"),
        ("diskutil eraseDisk APFS X /dev/disk2", "disque"),
        ("rm -rf /Users", "supprime"),
    ],
)
def test_suspicious_commands(mac, command, reason):
    assert any(reason in text for _, text in rules.check_text(command))


@pytest.mark.parametrize(
    "command",
    [
        "xattr -l x.app",
        "xattr -p com.apple.quarantine x.dmg",
        "spctl --assess -v x.app",
        "csrutil status",
        "security find-certificate -a",
        "security find-generic-password -s Chrome",
        "osascript -e 'display notification \"fini\"'",
        "echo aGk= | base64 -D",
        "ls ~/Library/LaunchAgents/",
        "cp ~/Library/LaunchAgents/x.plist ~/Documents",
        "launchctl list",
        "diskutil list",
        "rm -rf /Users/moi/projet/build",
        "brew install jq",
    ],
)
def test_ordinary_commands(mac, command):
    assert rules.check_text(command) == []


def test_mac_programs_are_recognised(mac, tmp_path):
    path = tmp_path / "facture.pdf"
    fat = b"\xca\xfe\xba\xbe" + (2).to_bytes(4)
    for start in (b"\xcf\xfa\xed\xfe", fat):
        path.write_bytes(start + b"\0" * 20)
        assert analyse_file(path).level == "dangereux"
    java = tmp_path / "A.class"
    java.write_bytes(b"\xca\xfe\xba\xbe" + (65).to_bytes(4))
    assert rules.check_file(java) == []


# Secrets et refus


@pytest.mark.parametrize(
    "path",
    [
        "/Users/u/Library/Keychains/login.keychain-db",
        "/Users/u/Library/Messages/chat.db",
        "/Users/u/Library/Mail",
        "/Users/u/Library/Safari/History.db",
        "/Users/u/Library/Containers/com.apple.Safari/Data/x",
        "/Users/u/Library/Application Support/Google/Chrome/Default/Login Data",
        "/Users/u/Library/Application Support/Firefox/Profiles/x/key4.db",
        "/System/Volumes/Data/Users/u/Library/Cookies/x",
        "/.vol/16777220/1234",
    ],
)
def test_mac_secrets_are_refused(mac, path):
    assert sensitive(path)
    with pytest.raises(Refused, match="secrets"):
        read(path)


def test_ordinary_mac_files_are_not_refused():
    assert not sensitive("/Users/u/Library/LaunchAgents/x.plist")
    assert not sensitive("/Users/u/Documents/notes.txt")


def test_a_privacy_refusal_says_what_to_do(mac, monkeypatch, tmp_path):
    def refuse(path):
        raise PermissionError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(mac, "open_file", refuse)
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")
    with pytest.raises(Refused, match="Réglages Système"):
        read(str(tmp_path / "x.txt"))
    assert "Réglages" not in mac.why(FileNotFoundError(errno.ENOENT, "absent"))


# Origine


def test_who_signed():
    details = "Authority=Developer ID Application: Outil SA (AB12)\nAuthority=Apple\n"
    assert signatures.signer(details) == Origin("signed", "Outil SA (AB12)")
    assert signatures.signer("Authority=Software Signing\n") == Origin("apple")
    for other in ("Signature=adhoc\n", "Authority=Apple Development: moi\n"):
        assert signatures.signer(other) is None


def test_a_signature_does_not_give_a_perfect_score():
    assert Origin("signed", "x").cap == Origin("store").cap == 75
    assert Origin("homebrew", "jq").unknown


def test_an_invalid_signature_is_never_read(monkeypatch):
    calls = []

    def codesign(*args):
        calls.append(args)
        return 1, "Authority=Software Signing\n"

    monkeypatch.setattr(signatures, "_codesign", codesign)
    assert signatures._signed("/x") is None
    assert len(calls) == 1 and "--verify" in calls[0]


def test_homebrew_is_not_read_again(monkeypatch):
    monkeypatch.setattr(signatures, "_sealed", lambda *_: False)
    monkeypatch.setattr(signatures, "_signed", lambda _path: 1 / 0)
    path = "/opt/homebrew/Cellar/jq/1.7/bin/jq"
    assert signatures._judge(path, _status()) == Origin("homebrew", "jq")


def _status(uid=0, dev=1):
    return os.stat_result([0o100755, 5, dev, 1, uid, 0, 10, 0, 0, 0])


@pytest.mark.parametrize(
    ("path", "uid", "read_only", "sealed"),
    [
        ("/bin/ls", 0, True, True),
        ("/System/Library/x", 0, True, True),
        ("/bin/ls", 0, False, False),  # protection de macOS désactivée
        ("/bin/ls", 501, True, False),
        ("/Users/u/x.sh", 501, False, False),
        ("/Users/u/x.sh", 0, True, False),
        ("/usr/local/bin/x", 0, True, False),
        ("/System/Volumes/Data/Users/u/x", 0, True, False),
    ],
)
def test_only_files_of_macos_are_sealed(monkeypatch, path, uid, read_only, sealed):
    """Les deux volumes ont le même numéro, et « / » est toujours en lecture seule."""

    def volume(asked):
        flag = os.ST_RDONLY if asked == "/" or read_only else 0
        return os.statvfs_result([0] * 8 + [flag, 255])

    monkeypatch.setattr(signatures.os, "statvfs", volume)
    monkeypatch.setattr(signatures.os, "stat", lambda _path: _status())
    assert signatures._sealed(path, _status(uid)) is sealed


def test_scripts_of_mac_interpreters():
    assert script(["/x/Python.app/Contents/MacOS/Python", "/x/a.py"]) == "/x/a.py"
    assert script(["osascript", "-e", "beep"]) == ""


# Téléchargements


def test_download_address():
    def note(value):
        return plistlib.dumps(value, fmt=plistlib.FMT_BINARY).hex(" ")

    assert downloads.parse(note(["https://a.example/x", "https://b"])).endswith("/x")
    assert downloads.parse(note(["", "https://b.example"])) == "https://b.example"
    for wrong in ("", "zz", "00ff", note({"a": 1}), note([1])):
        assert downloads.parse(wrong) == ""


# Processus

_START = "Thu Dec 25 10:00:00 2026"


def test_process_table():
    text = (
        f"    1     0     0  12345  1:02.50 02-03:04:05 {_START} Ss\n"
        f"  77     1   501      0  0:00.00       00:00 {_START} Z\n"
        "ligne illisible\n"
    )
    table = proc.rows(text)
    assert set(table) == {1, 77}
    assert table[1].cpu == 62.5 and table[1].age == 2 * 86400 + 3 * 3600 + 245
    assert table[1].started == _START and table[1].memory == 12345 * 1024
    assert table[77].zombie and table[77].age == 1


def test_arguments_stop_before_the_environment():
    data = (
        struct.pack("=i", 3) + b"/bin/outil\0\0\0\0outil\0deux mots\0-x\0CLE=secret\0"
    )
    assert proc.arguments(data) == ["outil", "deux mots", "-x"]
    for wrong in (b"", b"\1", struct.pack("=i", 0) + b"/x\0a\0"):
        assert proc.arguments(wrong) == []
    assert proc.arguments(struct.pack("=i", -5) + b"/x\0a\0") == []


def test_a_forged_line_is_not_believed():
    text = "  12 /usr/sbin/outil -d\n  34 malin\n  12 /bin/autre\n  99 inconnu\n"
    assert proc.commands(text, [12, 34]) == {34: ["malin"]}


def test_network():
    text = (
        "p10\nf5\nn127.0.0.1:631\nTST=LISTEN\nTQR=0\nf6\nn*:5000\nTST=LISTEN\n"
        "p11\nf3\nn10.0.0.2:5123->93.184.216.34:443\nTST=ESTABLISHED\n"
        "f4\nn[::1]:80\nTST=LISTEN\nf5\nnrien\nTST=LISTEN\n"
        "f6\nn10.0.0.2:1->10.0.0.3:2\nTST=CLOSED\n"
    )
    found = proc.sockets(text)
    assert set(found[10]) == {
        Socket(True, "127.0.0.1", 631),
        Socket(True, "0.0.0.0", 5000),
    }
    assert set(found[11]) == {
        Socket(False, "93.184.216.34", 443),
        Socket(True, "::1", 80),
    }


def test_services(tmp_path):
    text = "PID\tStatus\tLabel\n-\t0\tcom.a\n42\t0\tcom.b\n"
    assert proc.labels(text) == {42: "com.b"}
    (tmp_path / "x.plist").write_bytes(plistlib.dumps({"Label": "com.b"}))
    (tmp_path / "casse.plist").write_text("rien", encoding="utf-8")
    assert proc.agents([tmp_path]) == {"com.b", "casse"}


def test_temporary_programs():
    assert proc.signs("/private/tmp/x")
    assert proc.signs("/private/var/folders/ab/T/x")
    moved = "/private/var/folders/ab/AppTranslocation/X.app/Contents/MacOS/X"
    assert "temporaire" not in str(proc.signs(moved))


def test_inexact_arguments_do_not_name_a_script(monkeypatch):
    good = Origin("sealed")
    monkeypatch.setattr("michel.origin.find", lambda paths: dict.fromkeys(paths, good))
    row = proc.Row(9, 1, 0, 0, 0, 1, _START, False)
    monkeypatch.setattr(proc.os, "stat", lambda path: os.stat_result([0] * 10))
    argv = ["/bin/bash", "/usr/bin/outil"]
    assert proc._source(row, argv, True, "/bin/bash") == good
    assert proc._source(row, argv, False, "/bin/bash").unknown
    assert proc._source(row, ["/bin/bash", "outil"], True, "/bin/bash").unknown


# Lancement avec la session


def test_startup_can_be_added_and_removed(mac, monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    mac.startup.install()
    [path] = (tmp_path / "Library/LaunchAgents").iterdir()
    content = plistlib.loads(path.read_bytes())
    assert content["RunAtLoad"] and content["ProgramArguments"][-1] == "--background"
    mac.startup.uninstall()
    mac.startup.uninstall()
    assert not path.exists()
    monkeypatch.setattr(sys, "frozen", True, raising=False)  # dans l'application
    mac.startup.install()
    content = plistlib.loads(path.read_bytes())
    assert content["ProgramArguments"] == [sys.executable, "--background"]
    assert mac.startup.installed()
    monkeypatch.setattr(sys, "executable", "/ailleurs/Michel")
    assert not mac.startup.installed()


# Sur un vrai Mac


@pytest.fixture
def child():
    code = (
        "import socket; s = socket.create_server(('127.0.0.1', 0));"
        "print(s.getsockname()[1], flush=True); input()"
    )
    pipe = subprocess.PIPE
    command = [sys.executable, "-c", code, "deux mots"]
    with subprocess.Popen(command, stdin=pipe, stdout=pipe) as process:
        assert process.stdout
        yield process, int(process.stdout.readline())
        process.kill()


@pytest.mark.macos
def test_real_process_is_read_then_stopped_with_consent(child, tmp_path):
    process, port = child
    [running] = proc.processes([process.pid])
    assert running.argv[-1] == "deux mots" and running.mine and running.memory > 0
    assert running.program and running.parent.endswith(f"({os.getpid()})")
    assert Socket(True, "127.0.0.1", port) in (running.activity.sockets or ())
    [found] = scan([process.pid])
    [action] = actions_for(found.event)
    gate = Gate(tmp_path, lambda text: None)
    gate.grant(action)
    assert gate.execute(action)[0] == "Processus arrêté."


@pytest.mark.macos
def test_real_scan():
    found = proc.processes()
    assert len(found) > 20 and any(not running.mine for running in found)
    assert os.getpid() in proc.pids()
    memory, _, age = proc.own_use()
    assert memory > 0 and age >= 1


@pytest.mark.macos
def test_real_origins(tmp_path):
    assert signatures.find(["/bin/ls"])["/bin/ls"] == Origin("sealed")
    assert analyse_command("ls -la").level == "probablement légitime"
    notes = tmp_path / "notes.txt"
    notes.write_text("bonjour", encoding="utf-8")
    assert analyse_file(notes).level == "inconnu"
    copy = tmp_path / "ls"
    copy.write_bytes(Path("/bin/ls").read_bytes())
    assert signatures.find([str(copy)])[str(copy)] == Origin("apple")
    data = copy.read_bytes()
    changed = data.replace(b"usage: ", b"usagE: ")
    assert changed != data
    copy.write_bytes(changed)
    assert signatures.find([str(copy)])[str(copy)].unknown


@pytest.mark.macos
def test_real_download_address(tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("bonjour", encoding="utf-8")
    assert provenance.address(path) == ""
    value = plistlib.dumps(["https://example.org/x"], fmt=plistlib.FMT_BINARY).hex()
    name = "com.apple.metadata:kMDItemWhereFroms"
    subprocess.run(["xattr", "-w", "-x", name, value, str(path)], check=True)
    assert analyse_file(path).site == "example.org"


@pytest.mark.macos
def test_real_shortcuts_are_accepted():
    # Dans un autre processus : ils disparaissent avec lui.
    code = (
        "from michel.platforms.macos import shortcuts as s;"
        "s.listen(dict.fromkeys(s.KEYS, print)); s.listen({}); print(len(s._kept))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8"
    )
    assert done.stdout.strip() == "1", done.stderr


def test_a_closed_alert_opens_nothing():
    opened: list[str] = []
    for action in ("com.apple.UNNotificationDismissActionIdentifier", alerts._OPENED):
        alerts._open["essai"] = opened.append
        alerts.clicked("essai", action)
    alerts.clicked("essai", alerts._OPENED)  # une seule réponse
    assert opened == [""] and not alerts._open


def test_a_refusal_is_said():
    said: list[str] = []
    alerts._refused[:] = [said.append]
    alerts._decided(True, None)
    assert not said


@pytest.mark.macos
def test_real_refusal_is_said():
    said: list[str] = []
    alerts._refused[:] = [said.append]
    alerts._decided(False, None)
    assert "Réglages Système" in said[0]


def test_capture_leaves_no_file(monkeypatch, tmp_path):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    tool = tmp_path / "outil"
    monkeypatch.setattr(capture, "_TOOL", str(tool))
    for work, wanted in (("printf image >$3", b"image"), ("exit 1", b"")):
        tool.write_text(f"#!/bin/sh\n{work}\n", encoding="utf-8")
        tool.chmod(0o700)
        assert capture.choose() == wanted
        assert list(tmp_path.iterdir()) == [tool]
    tool.write_text("#!/bin/sh\nexit 9\n", encoding="utf-8")
    with pytest.raises(OSError, match="refusé"):
        capture.choose()
    assert list(tmp_path.iterdir()) == [tool]


@pytest.mark.macos
def test_real_objects_call_back():
    objc.framework("Foundation")
    assert objc.read(objc.string("été 🦉")) == "été 🦉" and objc.read(None) == ""
    called: list = []
    work = objc.block(lambda: called.append(1), b"v@?")
    with objc.pool():
        kind = objc.named("NSBlockOperation")
        objc.call(objc.call(kind, "blockOperationWithBlock:", work), "start")
    assert called == [1]
    with pytest.raises(OSError):
        objc.named("MichelInconnu")


@pytest.mark.macos
def test_real_alert_answers_macos():
    """Sans application, seul l'objet que macOS prévient peut être essayé."""
    assert not alerts.available()
    shown: list[int] = []
    done = objc.block(shown.append, b"v@?Q", ctypes.c_ulong)
    center = "userNotificationCenter:"
    objc.call(
        alerts.delegate(),
        f"{center}willPresentNotification:withCompletionHandler:",
        *(objc.VOID(), objc.VOID(), done),
        result=None,
    )
    assert shown == [alerts._SHOWN]
    ended: list[int] = []
    end = objc.block(lambda: ended.append(1), b"v@?")
    objc.call(
        alerts.delegate(),
        f"{center}didReceiveNotificationResponse:withCompletionHandler:",
        *(objc.VOID(), objc.VOID(), end),
        result=None,
    )
    assert ended == [1]


@pytest.mark.macos
def test_real_pasteboard():
    before = pasteboard.mark()
    subprocess.run(
        ["pbcopy"], input="été 'x'".encode(), check=True, env={"LANG": "fr_FR.UTF-8"}
    )
    assert pasteboard.mark() != before
    assert pasteboard.text() == "été 'x'"
    with objc.pool():  # comme un gestionnaire de mots de passe
        board = pasteboard._board()
        objc.call(board, "clearContents", result=ctypes.c_long)
        for kind, text in ((pasteboard._TEXT, "secret"), (pasteboard._SECRET[0], "")):
            objc.call(
                board,
                "setString:forType:",
                objc.string(text),
                objc.string(kind),
                result=ctypes.c_bool,
            )
    assert pasteboard.text() == ""


@pytest.mark.macos
def test_real_keychain(monkeypatch):
    # Un autre nom : la vraie clé de la personne qui lance les tests reste intacte.
    monkeypatch.setattr(keychain, "_SERVICE", f"{keychain._SERVICE}.{os.getpid()}")
    try:
        assert keychain.get() == ""
        for key in ("sk-un", "sk-deux"):
            keychain.store(key)
            assert keychain.get() == key
        # Chaque service a sa clé.
        assert keychain.get(VOICE_KEY) == ""
        keychain.store("sk-voix", VOICE_KEY)
        keychain.delete()
        assert (keychain.get(), keychain.get(VOICE_KEY)) == ("", "sk-voix")
    finally:
        keychain.delete()
        keychain.delete(VOICE_KEY)
    assert keychain.get() == ""


@pytest.mark.parametrize(
    ("bottom", "height", "grown", "top"),
    [
        (400, 100, 46, 454),  # elle grandit vers le bas : son haut revient en place
        (400, 54, -46, 500),  # elle rétrécit : de même
        (50, 300, 200, 320),  # le bas de l'écran l'arrête
        (10, 300, 200, 310),  # déjà plus bas : elle ne bouge pas
    ],
)
def test_the_top_of_the_bar_stays_in_place(bottom, height, grown, top):
    assert windows.lowered(bottom, height, grown, floor=20) == top


@pytest.mark.macos
def test_real_screen_is_read():
    objc.framework("AppKit")
    with objc.pool():
        screen = objc.call(objc.named("NSScreen"), "mainScreen")
        frame = windows._rect(screen, "frame")
    assert frame.width > 0 and frame.height > 0


class Toolbox:
    """AudioToolbox de façade : livre un morceau de son, et note les appels."""

    def __init__(self, wrong: str = ""):
        self.wrong, self.calls = wrong, []
        self.received: Any = None

    def __getattr__(self, name):
        def called(*arguments):
            self.calls.append(name.removeprefix("AudioQueue"))
            if name == "AudioQueueNewInput":
                self.received = arguments[1]
                arguments[-1]._obj.value = 1
            return int(name.endswith(self.wrong)) if self.wrong else 0

        return called

    def deliver(self, sound: bytes) -> None:
        data = ctypes.create_string_buffer(sound, len(sound))
        piece = microphone._Buffer(len(sound), ctypes.addressof(data), len(sound))
        self.received(None, None, ctypes.pointer(piece), None, 0, None)


@pytest.fixture
def toolbox(monkeypatch):
    fake = Toolbox()
    monkeypatch.setattr(microphone, "_toolbox", lambda: fake)
    monkeypatch.setattr(microphone, "permission", lambda: 3)
    monkeypatch.setattr(microphone, "_plugged", lambda: True)
    return fake


def refuse(reason: str) -> None:
    raise AssertionError(reason)


def test_sound_stays_in_memory_until_closed(toolbox):
    mic = microphone.Microphone(refuse)
    toolbox.deliver(b"ab")
    toolbox.deliver(b"cd")
    assert mic.close() == b"abcd"
    assert toolbox.calls[-2:] == ["Stop", "Dispose"]
    count = len(toolbox.calls)
    toolbox.deliver(b"ef")  # morceau arrivé trop tard : macOS ne le remplira plus
    assert len(toolbox.calls) == count
    mic.close()
    assert len(toolbox.calls) == count  # fermé une seule fois


def test_an_endless_recording_is_cut(toolbox, monkeypatch):
    monkeypatch.setattr(microphone, "SOUND_LIMIT", 4)
    mic = microphone.Microphone(refuse)
    for _ in range(5):
        toolbox.deliver(b"abc")
    assert mic.close() == b"abcabc"


@pytest.mark.parametrize("wrong", ["NewInput", "AllocateBuffer", "Start"])
def test_a_microphone_that_does_not_open_is_released(toolbox, wrong):
    toolbox.wrong = wrong
    with pytest.raises(OSError, match="introuvable"):
        microphone.Microphone(refuse)
    assert toolbox.calls[-2:] == ["Stop", "Dispose"]


@pytest.mark.parametrize(
    ("answer", "message", "asked"),
    [(0, "réponds", 1), (1, "Réglages Système", 0), (2, "Réglages Système", 0)],
)
def test_nothing_opens_without_permission(toolbox, monkeypatch, answer, message, asked):
    questions = []
    monkeypatch.setattr(microphone, "permission", lambda: answer)
    monkeypatch.setattr(microphone, "available", lambda: True)
    monkeypatch.setattr(microphone, "_ask", lambda: questions.append(1))
    with pytest.raises(OSError, match=message):
        microphone.Microphone(refuse)
    assert len(questions) == asked and toolbox.calls == []


def test_no_microphone_is_said(toolbox, monkeypatch):
    monkeypatch.setattr(microphone, "_plugged", lambda: False)
    with pytest.raises(OSError, match="branché"):
        microphone.Microphone(refuse)
    assert toolbox.calls == []


def test_the_app_says_why_it_listens():
    # Sans cette phrase, macOS arrête l'application au premier clic.
    recipe = Path(__file__).parents[1] / "packaging/macos/michel.spec"
    assert microphone._REASON in recipe.read_text(encoding="utf-8")


@pytest.mark.macos
def test_real_permission_is_read():
    assert microphone.permission() in range(4)
    assert not microphone.available()  # lancé depuis le code


@pytest.mark.macos
@pytest.mark.skipif(
    "CI" not in os.environ, reason="n'ouvre jamais le micro de quelqu'un"
)
def test_real_microphone():
    """Les machines de GitHub n'ont pas toutes un micro : le refus doit être clair."""
    try:
        mic = microphone.Microphone(refuse)
    except OSError as error:
        assert str(error)
        warnings.warn(f"micro : {error}", stacklevel=1)  # visible dans la CI
        return
    time.sleep(1.5)
    sound = mic.close()
    warnings.warn(f"micro : {len(sound)} octets", stacklevel=1)
    assert 16_000 < len(sound) < 64_000


# Voix

LISTED = """Amélie              fr_CA    # Bonjour ! Je m’appelle Amélie.
Bad News            en_US    # Hello! My name is Bad News.
Eddy (Français (France)) fr_FR    # Bonjour ! Je m’appelle Eddy.
Samantha            en_US    # Hello! My name is Samantha.
Thomas              fr_FR    # Bonjour ! Je m’appelle Thomas.
Majed               ar_001   # مرحبًا
"""


def test_voices_are_listed_by_language():
    names = ["Amélie", "Thomas", "Eddy (Français (France))"]
    assert speaker.read_voices(LISTED, "fr") == names
    assert speaker.read_voices(LISTED, "ar") == ["Majed"]
    assert speaker.read_voices(LISTED, "de") == []


@pytest.mark.parametrize(
    ("language", "asked", "voice"),
    [
        ("fr", "", "Thomas"),
        ("fr", "Amélie", "Amélie"),
        ("fr", "-o /tmp/x", "Thomas"),
        ("en", "Thomas", "Samantha"),
        ("ar", "", "Majed"),
    ],
)
def test_the_text_is_not_in_the_command(monkeypatch, language, asked, voice):
    calls = []
    mouth = speaker.Speaker()
    voices = lambda code: speaker.read_voices(LISTED, code)  # noqa: E731
    monkeypatch.setattr(mouth, "voices", voices)
    monkeypatch.setattr(mouth, "run", lambda *call: calls.append(call) or 0)
    mouth.say("secret [[slnc 9]]", language, asked, 1.5)
    line = ["/usr/bin/say", "-v", voice, "-r", "270", "-f", "-"]
    assert calls == [(line, b"secret [ [slnc 9]]")]
    monkeypatch.setattr(mouth, "run", lambda *_: 1)
    with pytest.raises(OSError, match="arrêté"):
        mouth.say("bonjour", language, asked, 1)
    with pytest.raises(OSError, match="aucune voix pour cette langue"):
        mouth.say("hallo", "de", "", 1)


@pytest.mark.macos
def test_real_voices():
    assert speaker.Speaker().voices("en")


@pytest.mark.macos
@pytest.mark.skipif("CI" not in os.environ, reason="ne fait pas de bruit chez toi")
def test_real_voice_is_heard():
    """Les machines de GitHub n'ont pas toutes un haut-parleur."""
    with speaker.Speaker() as mouth:
        late = threading.Timer(20, mouth.stop)
        late.start()
        start = time.monotonic()
        try:
            mouth.say("Hello, I am Michel.", "en", "", 1)
            warnings.warn(f"voix : {time.monotonic() - start:.1f} s", stacklevel=1)
        except OSError as error:
            warnings.warn(f"voix : {error}", stacklevel=1)
        late.cancel()


@pytest.mark.macos
def test_real_sound_ends_and_stops(silence):
    """Un silence. Sans haut-parleur, le refus doit être clair."""
    for wait, limit in ((0, 2.9), (0.3, 1)):
        heard = player.Player()
        if wait:
            threading.Timer(wait, heard.stop).start()
        start = time.monotonic()
        try:
            heard.play(silence(1 if not wait else 5))
        except OSError as error:
            warnings.warn(f"son : {error}", stacklevel=1)
        spent = time.monotonic() - start
        warnings.warn(f"son : {spent:.1f} s", stacklevel=1)
        assert spent < limit
    with pytest.raises(OSError, match="jouer"):
        player.Player().play(b"pas un son")
