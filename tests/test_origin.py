import hashlib
from pathlib import Path

import pytest

from michel import origin
from michel.analysis import analyse_command, analyse_file, score
from michel.origin import Origin, find, of_command, script

packages = pytest.importorskip("michel.platforms.linux.packages")


@pytest.fixture
def installed(tmp_path, monkeypatch):
    """Un faux programme installé par le paquet « outil »."""
    program = tmp_path / "outil"
    program.write_text("contenu", encoding="utf-8")
    program.chmod(0o755)
    info = tmp_path / "info"
    info.mkdir()
    total = hashlib.md5(b"contenu", usedforsecurity=False).hexdigest()
    (info / "outil.md5sums").write_text(
        f"{total}  {str(program)[1:]}\n", encoding="utf-8"
    )
    monkeypatch.setattr(packages, "_INFO", info)
    monkeypatch.setattr(packages, "_protected", lambda path: True)
    monkeypatch.setattr(
        packages, "_packages", lambda paths: {p: "outil:amd64" for p in paths}
    )
    monkeypatch.setattr(packages, "_cache", {})
    monkeypatch.setenv("PATH", str(tmp_path))
    return program


def test_package_then_modified_file(installed):
    assert str(of_command("outil --aide")) == "paquet outil, non modifié"
    event = analyse_command("outil --aide")
    assert (event.trust, event.level) == (90, "probablement légitime")
    installed.write_text("piégé", encoding="utf-8")
    event = analyse_command("outil --aide")
    assert event.level == "dangereux" and "paquet" in event.reasons[0]


def test_file_the_user_could_have_replaced_is_unknown(tmp_path):
    path = tmp_path / "outil"
    path.write_text("contenu", encoding="utf-8")
    assert find([str(path)])[str(path)].unknown  # appartient à l'utilisateur
    assert find(["/absent"])["/absent"].unknown


def test_unknown_is_neither_safe_nor_doubtful(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("bonjour", encoding="utf-8")
    event = analyse_file(path)
    assert (event.trust, event.level) == (60, "inconnu")
    assert "origine inconnue" in event.reasons[0]
    path = tmp_path / "x.sh"
    path.write_text("#!/bin/sh\nchmod 777 y\n", encoding="utf-8")
    event = analyse_file(path)
    assert event.level == "douteux" and "origine inconnue" in event.reasons[-1]


@pytest.mark.parametrize(
    ("command", "kind"),
    [
        ("cd /tmp && export A=1", "builtin"),
        ("cd /tmp; outil", "package"),
        ("A=1 outil 2>/dev/null | outil", "package"),
        ('echo "$(absent)"', "unknown"),
        ("echo $(outil) mot", "package"),
        ("outil; ./script.sh", "unknown"),
        ("absent", "unknown"),
        ("# rien", "unknown"),
        ("outil 'pas fermé", "unknown"),
        ("", "unknown"),
    ],
)
def test_least_known_program_decides(installed, command, kind):
    assert of_command(command).kind == kind


def test_interpreters_are_judged_on_their_script(installed):
    installed.rename(installed.with_name("bash"))
    total = "outil.md5sums"
    sums = packages._INFO / total
    sums.write_text(
        sums.read_text(encoding="utf-8").replace("/outil\n", "/bash\n"),
        encoding="utf-8",
    )
    assert of_command("bash").kind == "package"
    assert of_command("bash -c 'echo'").kind == "inline"
    assert of_command("bash /absent.sh").unknown
    assert of_command("echo x | bash").unknown


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["/usr/bin/python3", "-u", "x.py"], "x.py"),
        (["python3.14", "-m", "http.server"], ""),
        (["-bash"], None),
        (["sh", "-lc", "ls"], ""),
        (["vim", "x.py"], None),
        ([], None),
    ],
)
def test_script(argv, expected):
    assert script(argv) == expected


def test_shown_path_is_short():
    path = f"{Path.home()}/./x.sh"
    assert str(Origin("unknown", path)) == "inconnue : ~/x.sh"


def test_origin_never_raises_a_score():
    found = [(65, "signe")]
    assert score("commande", "x", found, 90, source=Origin("package")).trust == 25
    assert score("commande", "x", [], 90, source=Origin("system")).trust == 75


def test_compiled_program_counts_on_its_package(installed, monkeypatch):
    installed.write_bytes(b"\x7fELF" + b"\0" * 20)
    assert analyse_file(installed).level == "dangereux"  # modifié depuis
    known = Origin("package", "outil")
    monkeypatch.setattr(origin, "find", lambda paths: dict.fromkeys(paths, known))
    assert analyse_file(installed).trust == 90
    unknown = Origin("unknown", "x")
    monkeypatch.setattr(origin, "find", lambda paths: dict.fromkeys(paths, unknown))
    assert analyse_file(installed).trust == 45
