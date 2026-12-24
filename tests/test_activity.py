import os
import socket

import pytest

from michel.activity import Activity, Socket, check, details

proc = pytest.importorskip("michel.platforms.linux.proc")
PROC, enabled_units, known_sockets = proc.PROC, proc.enabled_units, proc.sockets
read = proc.read_activity


def reasons(activity, unknown=True, opened_code=False):
    return [text for _, text in check(activity, unknown, opened_code)]


@pytest.mark.parametrize(
    ("family", "host"), [(socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")]
)
def test_reads_real_connections(family, host):
    if family == socket.AF_INET6 and not socket.has_ipv6:
        return
    with socket.create_server((host, 0), family=family) as server:
        port = server.getsockname()[1]
        with socket.create_connection((host, port)):
            found = read(PROC / str(os.getpid()), known_sockets(PROC), set())
    assert Socket(True, host, port) in found.listens
    assert Socket(False, host, port) in (found.sockets or ())
    assert found.remotes == []  # ne sort pas de la machine
    assert found.ancestors


def test_decodes_addresses(tmp_path):
    (tmp_path / "net").mkdir()
    end = "00:0 0:0 0 0 0"
    (tmp_path / "net/tcp").write_text(
        f"titre\n0: 00000000:1F40 00000000:0000 0A {end} 11 1\n"
        f"1: 0100007F:0050 057100CB:01BB 01 {end} 12 1\n"
        f"2: 0100007F:0050 057100CB:01BB 06 {end} 13 1\n",
        encoding="utf-8",
    )
    (tmp_path / "net/tcp6").write_text(
        f"titre\n0: {'0' * 32}:0050 "
        f"0000000000000000FFFF0000057100CB:01BB 01 {end} 14\n",
        encoding="utf-8",
    )
    found = known_sockets(tmp_path)
    assert found["11"] == Socket(True, "0.0.0.0", 8000)
    assert found["12"] == found["14"] == Socket(False, "203.0.113.5", 443)
    assert set(found) == {"11", "12", "14"}


def test_network_counts_only_for_unknown_programs():
    busy = Activity(
        (Socket(True, "0.0.0.0", 80), Socket(False, "203.0.113.5", 443)), "cron"
    )
    assert len(reasons(busy)) == 3
    assert reasons(busy, unknown=False) == []
    assert reasons(Activity((Socket(True, "127.0.0.1", 80),))) == []


def test_code_started_by_a_document_reader():
    reader = Activity((), "", ("evince", "gnome-shell"))
    assert reasons(reader, unknown=False, opened_code=True)
    assert not reasons(reader, unknown=False)
    assert not reasons(Activity((), "", ("bash", "evince")), opened_code=True)


def test_autostart(tmp_path):
    units = tmp_path / "units"
    (units / "default.target.wants").mkdir(parents=True)
    (units / "default.target.wants/outil.service").touch()
    enabled = enabled_units(units)
    folder = tmp_path / "12"
    folder.mkdir()

    def start(group):
        (folder / "cgroup").write_text(f"0::{group}\n", encoding="utf-8")
        return read(folder, {}, enabled).autostart

    user = "/user.slice/user-1000.slice/user@1000.service/app.slice"
    assert "outil.service" in start(f"{user}/outil.service")
    assert "(mon-app)" in start(rf"{user}/app-mon\x2dapp@autostart.service")
    assert start(f"{user}/autre.service") == ""
    assert start("/system.slice/outil.service") == ""


def test_details():
    many = tuple(Socket(False, f"203.0.113.{n}", 443) for n in range(8))
    rows = dict(details(Activity(many)))
    assert "3 autres" in rows["Connecté à"]
    assert "aucune" in dict(details(Activity(())))["Réseau"]
    assert "illisible" in dict(details(Activity()))["Réseau"]
