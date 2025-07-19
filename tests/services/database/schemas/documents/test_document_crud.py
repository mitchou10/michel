from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database.connector.db import Base
from services.database.schemas.documents.crud import DocumentCrud
from services.database.schemas.documents.schema import (
    DocumentCreate,
    DocumentUpdate,
)

# Config SQLite in-memory
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# Override `get_db()` used in BaseCrud
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


get_db = contextmanager(override_get_db)

# Instanciation du CRUD avec override de get_db
document_crud = DocumentCrud()
document_crud.get_db = get_db


# Initialisation de la base pour chaque test
@pytest.fixture(scope="function", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_create_document():
    data = DocumentCreate(
        owner_id="user_001",
        title="test",
        topics=["pytest"],
    )

    document = document_crud.create(data)

    assert document.id is not None
    assert document.title == "test"
    assert document.topics == ["pytest"]


def test_get_document():
    data = DocumentCreate(title="To retrieve", owner_id="user_get")
    created = document_crud.create(data)

    found = document_crud.get(created.id)
    assert found is not None
    assert found.id == created.id


def test_update_document():
    created = document_crud.create(
        DocumentCreate(title="fdsfsdf", owner_id="user_update")
    )

    updated = document_crud.update(created.id, DocumentUpdate(title="Updated"))
    assert updated.title == "Updated"


def test_delete_document():
    created = document_crud.create(DocumentCreate(owner_id="test1", title="test"))

    success = document_crud.delete(created.id)
    assert success is True

    not_found = document_crud.get(created.id)
    assert not_found is None
