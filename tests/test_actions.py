import pytest

from michel.actions import ActionError, Gate, actions_for
from michel.analysis import analyse_clipboard, analyse_command, analyse_file


@pytest.fixture
def gate(tmp_path):
    return Gate(tmp_path / "data", lambda text: None)


def test_nothing_runs_without_consent(gate, tmp_path):
    witness = tmp_path / "witness"
    [action] = actions_for(analyse_command(f"touch {witness}"))
    with pytest.raises(ActionError):
        gate.execute(action)
    assert not witness.exists()


def test_consent_is_single_use_and_bound_to_the_target(gate):
    [first] = actions_for(analyse_command("echo un"))
    [second] = actions_for(analyse_command("echo deux"))
    gate.grant(first, remember=True)  # « remember » est ignoré pour l'exécution
    with pytest.raises(ActionError):
        gate.execute(second)
    assert "un" in gate.execute(first)[0]
    with pytest.raises(ActionError):
        gate.execute(first)


def test_session_consent_covers_only_that_action(gate, tmp_path):
    [clear] = actions_for(analyse_clipboard("a"))
    gate.grant(clear, remember=True)
    gate.execute(clear)
    assert gate.allowed(actions_for(analyse_clipboard("b"))[0])
    assert not gate.allowed(actions_for(analyse_command("ls"))[0])


def test_quarantine_and_restore(gate, tmp_path):
    path = tmp_path / "x.sh"
    path.write_text("#!/bin/sh\n", encoding="utf-8")
    path.chmod(0o755)
    [action] = actions_for(analyse_file(path))
    gate.grant(action)
    _, event = gate.execute(action)
    assert not path.exists()
    assert gate.quarantined() == [event]

    [restore] = actions_for(event)
    assert restore.name == "restore"
    with pytest.raises(ActionError):
        gate.execute(restore)
    gate.grant(restore)
    gate.execute(restore)
    assert path.read_text(encoding="utf-8") == "#!/bin/sh\n"
    assert path.stat().st_mode & 0o777 == 0o600
    assert gate.quarantined() == []


def test_file_changed_since_analysis(gate, tmp_path):
    path = tmp_path / "x.sh"
    path.write_text("a", encoding="utf-8")
    [action] = actions_for(analyse_file(path))
    path.write_text("b", encoding="utf-8")
    gate.grant(action)
    with pytest.raises(ActionError):
        gate.execute(action)
    assert path.exists()


def test_risky_needs_reinforced_confirmation():
    assert actions_for(analyse_command("rm -rf ~"))[0].risky
    assert not actions_for(analyse_command("ls"))[0].risky
