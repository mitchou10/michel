"""Windows : processus, quarantaine, lecture, clé, démarrage et raccourcis.

Les essais marqués `real` demandent un vrai Windows, et la CI les lance.
"""

import ctypes
import json
import os
import struct
import subprocess
import sys
import threading
import time
import warnings
import zlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from michel import origin, platforms, reading
from michel.actions import ActionError, Gate, actions_for
from michel.analysis import analyse_file
from michel.models import Alert
from michel.origin import Origin
from michel.platforms.base import VOICE_KEY
from michel.platforms.windows import (
    Windows,
    alerts,
    commands,
    copied,
    files,
    launcher,
    microphone,
    overlay,
    player,
    proc,
    resolve,
    shell,
    shortcuts,
    speaker,
    startup,
    vault,
)
from michel.processes import scan

real = pytest.mark.skipif(sys.platform != "win32", reason="propre à Windows")


def in_wine():
    """Wine ne sait pas donner la ligne de commande d'un autre processus."""
    return hasattr(ctypes.CDLL("ntdll"), "wine_get_version")


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path / "data", lambda _text: None)


# Origine des programmes d'une commande


def said(*answers, end=True):
    rows = [{"kind": kind, "name": name} for kind, name in answers]
    if end:
        rows.append({"kind": "end", "name": ""})
    return "\n".join(json.dumps(row) for row in rows)


@pytest.mark.parametrize(
    ("answer", "kinds"),
    [
        (said(("cmdlet", "Microsoft.PowerShell.Management\\Get-Item")), ["builtin"]),
        (said(("cmdlet", "Autre\\Get-Item")), ["unknown"]),
        (said(("cmdlet", "Microsoft.PowerShell.Utility\\Invoke-Expression")), None),
        (said(("cmdlet", "Microsoft.PowerShell.Management\\Start-Process")), None),
        (said(("program", "C:\\Windows\\System32\\cmd.exe")), ["unknown"]),
        (said(("program", "C:\\Python\\python.exe")), ["unknown"]),
        (said(("program", "C:\\Windows\\System32\\rundll32.exe")), ["unknown"]),
        (said(("hidden", "$x")), ["unknown"]),
        (said(("code", "")), ["inline"]),
        (said(("autre", "x")), ["unknown"]),
        (said(), []),
        (said(("code", ""), end=False), []),
        ("", []),
    ],
)
def test_programs_of_a_command(answer, kinds):
    found = resolve.read(answer)
    assert [x.kind for x in found if isinstance(x, Origin)] == (
        kinds or found and ["unknown"] or []
    )


def test_the_least_sure_program_decides(monkeypatch):
    path = "C:\\Windows\\System32\\ipconfig.exe"
    listed = ("cmdlet", "Microsoft.PowerShell.Management\\Get-Item")
    monkeypatch.setattr(shell, "ask", lambda *_: said(listed, ("program", path)))
    for source in (Origin("windows"), Origin("publisher", "x"), Origin("unknown", "x")):
        monkeypatch.setattr(origin, "find", lambda paths, s=source: {path: s})
        assert resolve.of_command("x").cap == source.cap
    monkeypatch.setattr(shell, "ask", lambda *_: "")
    assert resolve.of_command("Get-Item").unknown


def test_a_very_long_command_is_not_sent():
    assert shell.ask("", "x" * 40_000) == ""


# Processus


@pytest.mark.parametrize(
    ("argv", "code"),
    [
        (["C:\\x\\powershell.exe", "-NoProfile", "-File", "a.ps1"], "a.ps1"),
        (["pwsh", "-ep", "bypass", "-f", "a.ps1"], "a.ps1"),
        (["powershell.exe", "-w", "hidden", "-enc", "aQBlAHgA"], ""),
        (["powershell.exe", "-ExecutionPolicy", "Bypass", "-c", "x"], ""),
        (["powershell.exe", "Get-Date"], ""),
        (["powershell.exe", "-NoExit"], None),
        (["cmd.exe", "/d", "/C", "dir"], ""),
        (["cmd.exe"], None),
        (["wscript.exe", "//B", "C:\\a.vbs"], "C:\\a.vbs"),
        (["rundll32.exe", "a.dll,x"], ""),
        (["C:\\Python\\python.exe", "C:\\a.py"], "C:\\a.py"),
        (["python.exe", "-c", "x"], ""),
        (["C:\\Windows\\notepad.exe", "C:\\a.txt"], None),
        ([], None),
    ],
)
def test_code_of_a_process(argv, code):
    assert proc.code(argv) == code


def test_connections():
    def port(number):
        return struct.pack(">H", number) + b"\0\0"

    v4 = struct.pack("<I", 2)
    v4 += struct.pack("<I4s4s4s4sI", 2, bytes(4), port(445), bytes(4), port(0), 7)
    v4 += struct.pack(
        "<I4s4s4s4sI", 5, b"\n\0\0\1", port(5000), b"\x08\x08\x08\x08", port(443), 7
    )
    v6 = struct.pack("<I", 1) + struct.pack(
        "<16sI4s16sI4sII",
        *(bytes(15) + b"\1", 0, port(80), bytes(16), 0, port(0), 2, 9),
    )
    found = proc.sockets(v4, v6)
    assert [str(s) for s in found[7]] == ["0.0.0.0:445", "8.8.8.8:443"]
    assert found[9][0].local and found[9][0].port == 80
    assert proc.sockets(b"", b"\xff\0\0\0") == {}  # réponse vide, puis coupée


def test_command_line_of_a_process():
    line = '"C:\\été\\a.exe" -x'
    letters = line.encode("utf-16-le")
    head = struct.pack("<HH", len(letters), len(letters) + 2).ljust(16, b"\7")
    assert proc.text(head + letters + b"\0\0reste") == line
    assert proc.text(b"") == ""


def test_unknown_command_line_is_not_trusted(monkeypatch, tmp_path):
    program = tmp_path / "python.exe"
    program.touch()
    safe = {str(program): Origin("windows", "Windows")}
    monkeypatch.setattr(origin, "find", lambda paths: safe)
    later = int((time.time() + 60 + proc._EPOCH) * 1e7)
    plain = proc.Details(program=str(program), argv=("python",), created=later)
    hidden = proc.Details(program=str(program), created=later)
    assert proc._source(plain, "python.exe", None).kind == "windows"
    assert proc._source(hidden, "python.exe", None).kind == "unknown"


def test_closing_the_session_is_announced():
    risky = Windows.session_programs
    assert risky.match("C:\\Windows\\Explorer.EXE")
    assert risky.match("C:\\Windows\\system32\\svchost.exe -k x")
    assert not risky.match("C:\\Program Files\\x\\notepad.exe")


@real
def test_real_processes(gate):
    code = "import socket, sys\ns = socket.create_server(('127.0.0.1', 0))\n"
    code += "print(s.getsockname()[1], flush=True)\nsys.stdin.read()"
    child = subprocess.Popen(
        [sys.executable, "-c", code, "été 'x' \"y\""],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert child.stdout
        port = int(child.stdout.readline())
        family = {child.pid} | {
            pid for pid, (parent, _) in proc._listed().items() if parent == child.pid
        }
        found = scan(family)  # le Python d'un venv en lance un autre
        assert child.pid in {p.pid for p in found}
        assert all(p.event.pid and p.program for p in found)
        assert any(s.port == port for p in found for s in p.activity.listens)
        if not in_wine():
            assert all("été 'x' \"y\"" in p.event.subject for p in found)
        assert all(p.memory > 100_000 for p in found)
        [mine] = [p for p in found if p.pid == child.pid]
        assert mine.parent.endswith(f"({os.getpid()})")
        assert not proc.still_running(child.pid, "1")  # même numéro, autre processus

        [action] = actions_for(mine.event)
        with pytest.raises(ActionError):
            gate.execute(action)
        assert child.poll() is None
        gate.grant(action)
        assert gate.execute(action)[0] == "Processus arrêté."
        assert child.wait(5) == 1
    finally:
        child.kill()
        child.communicate()


@real
def test_real_list_and_own_use():
    assert os.getpid() in proc.pids()
    everything = {p.pid: p for p in proc.processes()}
    assert not everything[os.getpid()].script == ""
    memory, cpu, age = proc.own_use()
    assert memory > 1_000_000 and cpu > 0 and age >= 1
    assert proc.split("") == () and proc.split('"a b" c') == ("a b", "c")


@real
def test_real_group_stops_everything(tmp_path):
    witness = tmp_path / "vivant"
    late = (
        f"import time, pathlib; time.sleep(4); pathlib.Path({str(witness)!r}).touch()"
    )
    code = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {late!r}])"
    job = commands.Job()
    process = subprocess.Popen(
        [sys.executable, "-c", "input();" + code],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    job.add(process)
    assert process.stdin
    process.stdin.write(b"\n")
    process.stdin.flush()
    time.sleep(1.5)
    job.stop()
    process.communicate(timeout=3)  # la sortie est fermée : plus personne ne la tient
    time.sleep(3.5)
    assert not witness.exists()


# Quarantaine


def isolated(gate, path):
    [action] = actions_for(analyse_file(path))
    gate.grant(action)
    return gate.execute(action)[1]


@pytest.mark.parametrize("size", [0, 5, 3_000_000])
def test_quarantine_changes_then_restores_the_content(
    gate, monkeypatch, tmp_path, size
):
    monkeypatch.setattr(platforms, "_system", Windows())
    path, data = tmp_path / "x.exe", (b"MZ\0\xff" * (size // 4 + 1))[:size]
    path.write_bytes(data)
    event = isolated(gate, path)
    kept = Path(event.quarantined)
    assert not path.exists() and gate.quarantined() == [event]
    assert not kept.read_bytes().startswith(b"MZ")
    assert size < 4 or b"MZ\0\xff" not in kept.read_bytes()

    [restore] = actions_for(event)
    with pytest.raises(ActionError):
        gate.execute(restore)
    gate.grant(restore)
    assert "préviendra" in gate.execute(restore)[0]
    assert path.read_bytes() == data
    assert not kept.exists() and gate.quarantined() == []
    with open(f"{path}:{files.ZONE}", "rb") as note:
        assert b"ZoneId=3" in note.read()


def test_a_damaged_copy_is_not_restored(gate, monkeypatch, tmp_path):
    monkeypatch.setattr(platforms, "_system", Windows())
    path = tmp_path / "x.exe"
    path.write_bytes(b"MZ")
    event = isolated(gate, path)
    Path(event.quarantined).write_bytes(b"autre chose, assez long pour un debut")
    [restore] = actions_for(event)
    gate.grant(restore)
    with pytest.raises(ActionError, match="abîmé"):
        gate.execute(restore)
    assert not path.exists() and Path(event.quarantined).exists()


@real
def test_real_quarantine_keeps_the_download_note(gate, tmp_path):
    path = tmp_path / "x.exe"
    path.write_bytes(b"MZ")
    text = b"[ZoneTransfer]\r\nZoneId=3\r\nHostUrl=https://a.example/x\r\n"
    Path(f"{path}:{files.ZONE}").write_bytes(text)
    [restore] = actions_for(isolated(gate, path))
    gate.grant(restore)
    gate.execute(restore)
    assert files.note(path) == text


@real
def test_real_file_in_use_stays_in_place(gate, tmp_path):
    path = tmp_path / "x.txt"
    path.write_text("bonjour", encoding="utf-8")
    [action] = actions_for(analyse_file(path))
    gate.grant(action)
    with open(path, "rb"), pytest.raises(ActionError, match="s'en sert encore"):
        gate.execute(action)
    assert path.read_text(encoding="utf-8") == "bonjour"
    assert list(gate.folder.iterdir()) == []


# Lecture par l'IA


def test_only_a_plain_path_is_accepted():
    for path in ("C:\\a.txt", "c:/a b/é.txt"):
        assert files.complete(path)
    for path in (
        "\\\\serveur\\a.txt",
        "\\\\?\\C:\\a.txt",
        "\\\\.\\PhysicalDrive0",
        "C:a.txt",
        "\\a.txt",
        "/etc/passwd",
        "C:\\a.txt:cache",
        "C:\\a.txt::$DATA",
        "a.txt",
        "",
    ):
        assert not files.complete(path)


def test_secrets_of_windows():
    home = "C:\\Users\\u\\"
    for path in (
        home + "AppData\\Local\\Google\\Chrome\\User Data\\x",
        home + "AppData\\Roaming\\GitHub CLI\\hosts.yml",
        home + "AppData\\Local\\Packages\\x",
        home + ".ssh\\id_rsa",
        "C:\\Windows\\System32\\config\\SAM",
    ):
        assert reading.sensitive(path)
    assert not reading.sensitive(home + "Documents\\notes.txt")


@real
def test_real_reading(tmp_path):
    folder = tmp_path / "un dossier"
    folder.mkdir()
    path = folder / "note.txt"
    path.write_text("bonjour", encoding="utf-8")
    assert reading.read(str(path)).endswith("\nbonjour")
    assert "note.txt" in reading.read(str(folder))
    hidden = tmp_path / ".ssh"
    hidden.mkdir()
    (hidden / "cle").write_text("secret", encoding="utf-8")
    for refused in (hidden / "cle", f"{path}:x", tmp_path / "absent", "C:\\x\\CON"):
        with pytest.raises(reading.Refused):
            reading.read(str(refused))
    os.close(files.open_file(str(path)))
    for refused in ("CON", str(folder / ".." / "un dossier" / "absent")):
        with pytest.raises(OSError):
            files.open_file(refused)


# Clé, démarrage et raccourcis


@real
def test_real_key(monkeypatch):
    monkeypatch.setattr(vault, "_SERVICE", "io.github.mitchou10.Michel.essai")
    vault.delete()
    assert vault.get() == ""
    try:
        for key in ("sk-abc", "sk-é" * 100):
            vault.store(key)
            assert vault.get() == key
        # Chaque service a sa clé.
        assert vault.get(VOICE_KEY) == ""
        vault.store("sk-voix", VOICE_KEY)
        vault.delete()
        assert (vault.get(), vault.get(VOICE_KEY)) == ("", "sk-voix")
    finally:
        vault.delete()
        vault.delete(VOICE_KEY)
    assert vault.get() == ""


def test_program_of_a_startup_entry(monkeypatch):
    monkeypatch.setenv("ESSAI", "C:\\x")
    for line, program in (
        ('"C:\\A b\\C.exe" --x', "c:\\a b\\c.exe"),
        ("C:\\A b\\c.exe --x", "c:\\a b\\c.exe"),
        ("%ESSAI%\\c.exe", "c:\\x\\c.exe"),
        ("", ""),
    ):
        assert startup.program(line) == program


@real
def test_real_startup(monkeypatch):
    winreg = startup._registry()

    monkeypatch.setattr(startup, "_NAME", "Michel (essai)")
    try:
        assert not startup.installed()
        startup.install()
        assert startup.installed()
        assert "Michel (essai)" in startup.programs().values()
        approved = winreg.CreateKey(winreg.HKEY_CURRENT_USER, startup._APPROVED)
        off = bytes([3]) + bytes(11)  # désactivé dans le Gestionnaire des tâches
        with approved:
            winreg.SetValueEx(approved, startup._NAME, 0, winreg.REG_BINARY, off)
        assert not startup.installed()
        startup.install()
        assert startup.installed()
    finally:
        startup.uninstall()
    assert not startup.installed()


@real
def test_real_shortcuts(monkeypatch):
    from michel.platforms.windows.api import library

    monkeypatch.setattr(shortcuts, "_started", False)
    seen, thread = [], []

    def note(name):
        thread.append(library("kernel32").GetCurrentThreadId())
        seen.append(name)

    threads = []
    start = shortcuts.threading.Thread

    def remember(**options):
        threads.append(start(**options))
        return threads[-1]

    monkeypatch.setattr(shortcuts.threading, "Thread", remember)
    shortcuts.listen({name: lambda n=name: note(n) for name in shortcuts.KEYS})
    [listener] = threads
    user = library("user32")
    for number in (1, 0):
        assert user.PostThreadMessageW(listener.native_id, 0x0312, number, None)
    for _ in range(50):
        if len(seen) == 2:
            break
        time.sleep(0.05)
    assert seen == ["clipboard", "bar"]
    # Déjà pris : c'est dit clairement.
    monkeypatch.setattr(shortcuts, "_started", False)
    with pytest.raises(OSError, match="refusé par Windows"):
        shortcuts.listen({})
    user.PostThreadMessageW(listener.native_id, 0x0012, None, None)  # fin de la boucle
    listener.join(5)
    assert not listener.is_alive()


# Bureau


ALERT = Alert("Copie dangereuse", "Elle lance un script.", "Voir", True)


def test_alert_fits_in_the_structure_of_windows():
    if ctypes.sizeof(ctypes.c_wchar) == 2:  # une lettre en prend 4 hors de Windows
        assert ctypes.sizeof(alerts.Notice) == 976
    long = Alert("é" * 200, "🦉" * 200, "Voir", False)
    built = alerts.notice(long, 1, 0, None)
    assert built.title == "é" * 62 + "…"
    assert built.text.endswith("🦉…") and alerts.short("court", 64) == "court"


def test_an_old_alert_never_closes_the_new_one(monkeypatch):
    monkeypatch.setattr(alerts, "library", lambda _name: Silent())
    opened: list[str] = []
    mine = alerts.Alerts()
    mine._window, mine._open, mine._number = 1, opened.append, 2
    calm = Alert("Copie", "", "Voir", False)
    mine._notice = alerts.notice(calm, 2, 1, None)
    mine._receive(1, alerts._ANSWER, 1, alerts._HIDDEN)
    assert mine._notice and not opened
    mine._receive(1, alerts._ANSWER, 2, alerts._CLICKED)
    mine._receive(1, alerts._ANSWER, 2, alerts._CLICKED)  # une seule réponse
    assert opened == [""] and not mine._notice


class Silent:
    def Shell_NotifyIconW(self, *_):
        return 1


@real
def test_real_alert_receives_the_click(monkeypatch):
    class Shell:
        """Sans bureau ouvert, Windows refuserait l'icône."""

        Shell_NotifyIconW = Silent.Shell_NotifyIconW

    load = alerts.library
    monkeypatch.setattr(
        alerts, "library", lambda name: Shell() if name == "shell32" else load(name)
    )
    clicked = threading.Event()
    mine = alerts.Alerts()
    mine.send(ALERT, lambda _token: clicked.set())
    # Comme le fait la barre des tâches, depuis un autre fil.
    load("user32").SendMessageW(mine._window, alerts._ANSWER, 1, alerts._CLICKED)
    assert clicked.wait(5)


def test_capture_waits_for_the_image_then_gives_up():
    tool = overlay.Overlay(0)
    assert not tool.closed("explorer.exe", 50)
    assert not tool.closed("snippingtool.exe", 55)
    assert not tool.closed("snippingtool.exe", 900)  # aussi longtemps qu'il faut
    assert not tool.closed("explorer.exe", 902)
    assert tool.closed("explorer.exe", 904)
    assert overlay.Overlay(0).closed("", 61)  # l'outil ne s'est jamais ouvert


def bitmap(width, height, bits, rows, kind=0, extra=b"", head=40):
    fields = (head, width, height, 1, bits, kind, 0, 0, 0, 0, 0)
    return struct.pack("<IiiHHIIiiII", *fields) + extra + rows


def pixels(data):
    """Les lignes d'un PNG fabriqué par Michel."""
    assert data.startswith(b"\x89PNG")
    begin = data.index(b"IDAT")
    size = int.from_bytes(data[begin - 4 : begin])
    return zlib.decompress(data[begin + 4 : begin + 4 + size])


def test_image_of_the_clipboard():
    # Deux lignes d'un pixel, la dernière d'abord : bleu en bas, rouge en haut.
    rows = b"\xff\0\0\0" + b"\0\0\xff\0"
    wanted = b"\0\xff\0\0" + b"\0\0\0\xff"
    assert pixels(copied.png(bitmap(1, 2, 32, rows))) == wanted
    assert pixels(copied.png(bitmap(1, 2, 24, rows))) == wanted  # avec son remplissage
    masks = copied._COLORS
    assert pixels(copied.png(bitmap(1, 2, 32, rows, 3, masks))) == wanted
    long = bitmap(1, -2, 32, rows, 3, masks + bytes(72), head=124)
    assert pixels(copied.png(long)) == wanted[4:] + wanted[:4]


@pytest.mark.parametrize(
    "data",
    [
        b"",
        bitmap(1, 2, 32, b"1234"),  # coupée
        bitmap(1, 2, 8, bytes(99)),
        bitmap(0, 2, 32, bytes(99)),
        bitmap(-1, 2, 32, bytes(99)),
        bitmap(2**30, 2**30, 32, bytes(99)),
        bitmap(1, 2, 32, bytes(99), 3, b"\1" * 12),
    ],
)
def test_a_bad_image_is_refused(data):
    assert copied.png(data) == b""


@real
def test_real_foreground():
    assert isinstance(overlay.front(), str)


@real
def test_real_start_menu(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path / "été"))
    assert not launcher.installed()
    launcher.add()
    launcher.add()  # remplace le premier
    assert launcher.installed()
    data = launcher.path().read_bytes()
    program, arguments = startup.program_here()
    assert data.startswith(b"L\0\0\0")
    assert program.name.encode("utf-16-le") in data
    assert arguments.encode("utf-16-le") in data
    launcher.remove()
    launcher.remove()
    assert not launcher.installed()


def test_icon_of_the_application():
    import runpy

    source = Path(__file__).parents[1] / "packaging/windows/icon.py"
    bundle = runpy.run_path(str(source))["bundle"]
    images = [b"x" * 16 + struct.pack(">2I", size, size) for size in (16, 256)]
    icon = bundle(images)
    assert struct.unpack_from("<3H", icon) == (0, 1, 2)
    for index, (image, side) in enumerate(zip(images, (16, 0), strict=True)):
        width, *_, length, start = struct.unpack_from("<4B2H2I", icon, 6 + 16 * index)
        assert width == side and icon[start : start + length] == image


# Micro


class Winmm:
    """`winmm` de façade : rend un son à la fermeture, et note les appels."""

    def __init__(self):
        self.calls, self.wrong, self.count = [], "", 1

    def waveInGetNumDevs(self):
        return self.count

    def waveInOpen(self, handle, _device, _sound, *_):
        handle._obj.value = 1
        return self._called("Open")

    def waveInAddBuffer(self, _handle, piece, _size):
        self.piece = piece._obj
        return self._called("AddBuffer")

    def waveInReset(self, _handle):
        ctypes.memmove(self.piece.data, b"abcd", 4)
        self.piece.recorded = 4
        return self._called("Reset")

    def _called(self, name):
        self.calls.append(name)
        return int(name == self.wrong)

    def __getattr__(self, name):
        return lambda *_: self._called(name.removeprefix("waveIn"))


@pytest.fixture
def winmm(monkeypatch):
    fake = Winmm()
    monkeypatch.setattr(microphone, "library", lambda _name: fake)
    monkeypatch.setattr(microphone, "_choices", lambda: ["Allow"])
    return fake


def refuse(reason):
    raise AssertionError(reason)


def test_sound_comes_back_once_the_microphone_is_closed(winmm):
    mic = microphone.Microphone(refuse)
    assert winmm.calls == ["Open", "PrepareHeader", "AddBuffer", "Start"]
    assert mic.close() == b"abcd"
    assert winmm.calls[4:] == ["Stop", "Reset", "UnprepareHeader", "Close"]
    assert mic.close() == b"" and len(winmm.calls) == 8  # fermé une seule fois


@pytest.mark.parametrize("wrong", ["PrepareHeader", "Start"])
def test_a_microphone_that_does_not_start_is_released(winmm, wrong):
    winmm.piece = microphone._Piece()
    winmm.piece.data = ctypes.addressof(room := ctypes.create_string_buffer(4))
    winmm.wrong = wrong
    with pytest.raises(OSError, match="introuvable"):
        microphone.Microphone(refuse)
    assert winmm.calls[-1] == "Close" and room


def test_a_blocked_or_missing_microphone_is_said(winmm, monkeypatch):
    winmm.count = 0
    with pytest.raises(OSError, match="branché"):
        microphone.Microphone(refuse)
    monkeypatch.setattr(microphone, "_choices", lambda: ["Allow", "Deny"])
    with pytest.raises(OSError, match="Paramètres"):
        microphone.Microphone(refuse)
    assert winmm.calls == []


@real
def test_real_privacy_choice_is_read():
    assert set(microphone._choices()) <= {"Allow", "Deny", "Prompt"}


@real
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


def test_the_text_to_read_is_not_in_the_command(monkeypatch):
    calls = []
    mouth = speaker.Speaker()
    monkeypatch.setattr(commands, "powershell", lambda: "powershell.exe")
    monkeypatch.setattr(
        mouth, "run", lambda line, **more: calls.append((line, more)) or 0
    )
    mouth.say("été; exit", "fr", "Hortense", 1.5)
    line, more = calls[0]
    script = " ".join(line)
    assert "exit 3" in script and "été" not in script
    asked = {"text": "été; exit", "language": "fr", "voice": "Hortense", "rate": 4}
    assert json.loads(more["asked"]) == asked
    for code, message in ((3, "aucune voix pour cette langue"), (1, "arrêté")):
        monkeypatch.setattr(mouth, "run", lambda *_, code=code, **__: code)
        with pytest.raises(OSError, match=message):
            mouth.say("bonjour", "fr", "", 1)


def test_voices_of_windows(monkeypatch):
    answer = """{"name": "Hortense"}\nbruit\n{"name": "Paul"}"""
    monkeypatch.setattr(shell, "ask", lambda *_: answer)
    assert speaker.Speaker().voices("fr") == ["Hortense", "Paul"]


def test_a_sound_is_silenced_before_it_is_freed(monkeypatch, silence):
    calls = []

    def play(sound, _module, flags):
        calls.append((sound, flags))
        return worked

    fake = SimpleNamespace(PlaySoundW=play)
    monkeypatch.setattr(player, "library", lambda _name: fake)
    worked = 1
    sound = silence(0.05)
    player.Player().play(sound)
    assert calls == [(sound, 7), (None, 0)]
    calls.clear()
    stopped = player.Player()
    stopped.stop()
    stopped.play(sound)
    assert calls == []  # arrêté avant d'avoir commencé
    worked = 0
    with pytest.raises(OSError, match="jouer"):
        player.Player().play(sound)


@real
def test_real_voices():
    assert speaker.Speaker().voices("en") or in_wine()


@real
@pytest.mark.skipif("CI" not in os.environ, reason="ne fait pas de bruit chez toi")
def test_real_voice_is_heard():
    """Les machines de GitHub n'ont pas toutes un haut-parleur."""
    with speaker.Speaker() as mouth:
        late = threading.Timer(40, mouth.stop)
        late.start()
        start = time.monotonic()
        try:
            mouth.say("Hello, I am Michel.", "en", "", 1)
            warnings.warn(f"voix : {time.monotonic() - start:.1f} s", stacklevel=1)
        except OSError as error:
            warnings.warn(f"voix : {error}", stacklevel=1)
        late.cancel()


@real
def test_real_speech_is_made():
    """La même voix, vers la mémoire : elle marche même sans haut-parleur."""
    script = speaker._OPEN + speaker._SAY.replace(
        "$voice.SetOutputToDefaultAudioDevice()",
        "$out = New-Object IO.MemoryStream; $voice.SetOutputToWaveStream($out)",
    )
    asked = {"text": "Hello, I am Michel.", "language": "en", "voice": "", "rate": 0}
    answer = shell.ask(script + "\n$out.Length", json.dumps(asked))
    if not in_wine():
        assert int(answer) > 20_000


@real
def test_real_sound_ends_and_stops(silence):
    """Un silence. Sans haut-parleur, le refus doit être clair."""
    for wait in (0, 0.3):
        heard = player.Player()
        if wait:
            threading.Timer(wait, heard.stop).start()
        start = time.monotonic()
        try:
            heard.play(silence(5 if wait else 1))
        except OSError as error:
            warnings.warn(f"son : {error}", stacklevel=1)
        assert time.monotonic() - start < 2
