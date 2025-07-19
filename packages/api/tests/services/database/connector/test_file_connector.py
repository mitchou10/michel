import shutil
import tempfile
from pathlib import Path

import pytest

from services.database.connector.file import LocalFileConnector


@pytest.fixture
def temp_dir():
    # Crée un dossier temporaire pour chaque test
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path)


@pytest.fixture
def connector(temp_dir):
    return LocalFileConnector(temp_dir)


@pytest.fixture
def source_file(temp_dir):
    path = Path(temp_dir) / "source.txt"
    path.write_text("Hello")
    return path


def test_create_file(connector, source_file):
    dest_id = "file1.txt"
    dest_path = connector.create(dest_id, source_file)

    assert dest_path.exists()
    assert dest_path.read_text() == "Hello"


def test_create_existing_file_raises(connector, source_file, temp_dir):
    dest_id = "file1.txt"
    connector.create(dest_id, source_file)

    # Nouveau fichier à tester
    new_file = Path(temp_dir) / "new_source.txt"
    new_file.write_text("New content")

    with pytest.raises(FileExistsError):
        connector.create(dest_id, new_file)


def test_update_file(connector, source_file, temp_dir):
    dest_id = "file1.txt"
    connector.create(dest_id, source_file)

    updated = Path(temp_dir) / "updated.txt"
    updated.write_text("Updated!")

    result_path = connector.update(dest_id, updated)
    assert result_path.exists()
    assert result_path.read_text() == "Updated!"


def test_update_missing_file_raises(connector, temp_dir):
    updated = Path(temp_dir) / "updated.txt"
    updated.write_text("Updated!")

    with pytest.raises(FileNotFoundError):
        connector.update("does_not_exist.txt", updated)


def test_get_existing_file(connector, source_file):
    dest_id = "file1.txt"
    connector.create(dest_id, source_file)

    path = connector.get(dest_id)
    assert path.exists()
    assert path.read_text() == "Hello"


def test_get_missing_file_raises(connector):
    with pytest.raises(FileNotFoundError):
        connector.get("missing.txt")


def test_delete_existing_file(connector, source_file):
    dest_id = "file1.txt"
    connector.create(dest_id, source_file)

    assert connector.delete(dest_id) is True
    assert not connector._resolve_path(dest_id).exists()


def test_delete_nonexistent_file(connector):
    assert connector.delete("not_found.txt") is False
