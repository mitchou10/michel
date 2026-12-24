import os

import pytest

from michel.llm import Brain
from michel.reading import Refused, names_secret, read, sensitive


@pytest.mark.parametrize(
    "path",
    [
        "/home/u/.ssh",
        "/home/u/.ssh/config",
        "/home/u/projet/.env",
        "/home/u/.env.local",
        "/home/u/.bash_history",
        "/home/u/snap/firefox/common/.mozilla/firefox/x/logins.json",
        "/home/u/.config/google-chrome/Default/Cookies",
        "/home/u/cle.PEM",
        "/etc/shadow",
        "/proc/12/environ",
    ],
)
def test_secrets_are_refused(path):
    assert sensitive(path)
    with pytest.raises(Refused, match="secrets"):
        read(path)


@pytest.mark.parametrize(
    "path", ["/etc/hosts", "/home/u/.bashrc", "/home/u/x.sh", "/proc/12/status"]
)
def test_ordinary_files_are_not(path):
    assert not sensitive(path)


def test_commands_naming_a_secret():
    assert names_secret("cat ~/.ssh/id_rsa")
    assert names_secret("grep x '$HOME/.netrc'") and names_secret("head .env")
    assert not names_secret("cat ~/.bashrc | grep PATH")


def test_link_to_a_secret_is_refused(tmp_path):
    (tmp_path / ".env").write_text("x", encoding="utf-8")
    link = tmp_path / "notes.txt"
    link.symlink_to(tmp_path / ".env")
    with pytest.raises(Refused, match="secrets"):
        read(str(link))


def test_reads_text_folder_and_program(tmp_path):
    path = tmp_path / "x.sh"
    path.write_text("echo bonjour\n", encoding="utf-8")
    title, content = read(str(path)).split("\n", 1)
    assert "13 octets" in title and "inconnue" in title
    assert content == "echo bonjour\n"
    assert read(str(tmp_path)).endswith("\nx.sh")
    path.write_bytes(b"\x7fELF\0\1\2 rien ici\0court\0https://example.org/a\0")
    lines = read(str(path)).splitlines()
    assert lines[1:] == ["https://example.org/a", " rien ici"]


def test_only_real_files(tmp_path):
    pipe = tmp_path / "tube"
    os.mkfifo(pipe)
    for path in (str(pipe), "relatif.txt", str(tmp_path / "absent"), "/dev/zero"):
        with pytest.raises(Refused):
            read(path)


def test_excerpt_is_masked_before_being_cut(tmp_path):
    key = "-----BEGIN PRIVATE KEY-----\n" + "A" * 20_000 + "\n-----END PRIVATE KEY-----"
    path = tmp_path / "x.txt"
    path.write_text(f"début\n{key}\nfin", encoding="utf-8")
    text = Brain.excerpt(str(path))
    assert "AAAA" not in text and "début" in text and "fin" in text
    path.write_text("Azerty123!", encoding="utf-8")
    assert "Azerty" not in Brain.excerpt(str(path))
    assert "pas lu" in Brain.excerpt("/etc/shadow")
