from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.database.connector.db import Base
from services.database.schemas.knowledge.crud import KnowledgeCrud
from services.database.schemas.knowledge.schema import (
    KnowledgeCreate,
    KnowledgeUpdate,
    VisibilityEnum,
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
knowledge_crud = KnowledgeCrud()
knowledge_crud.get_db = get_db


# Initialisation de la base pour chaque test
@pytest.fixture(scope="function", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_create_knowledge():
    data = KnowledgeCreate(
        name="Test Base",
        description="Desc",
        owner_id="user_001",
        topics=["pytest"],
        tags=["test"],
        extras={"origin": "unit"},
        source_url="https://example.com",
        visibility=VisibilityEnum.shared.value,
        version="v1.0",
    )

    knowledge = knowledge_crud.create(data)

    assert knowledge.id is not None
    assert knowledge.name == "Test Base"
    assert knowledge.visibility == VisibilityEnum.shared.value


def test_get_knowledge():
    data = KnowledgeCreate(
        name="To retrieve", description="Get test", owner_id="user_get"
    )
    created = knowledge_crud.create(data)

    found = knowledge_crud.get(created.id)
    assert found is not None
    assert found.id == created.id


def test_update_knowledge():
    created = knowledge_crud.create(
        KnowledgeCreate(name="Old", description="Before update", owner_id="user_update")
    )

    updated = knowledge_crud.update(created.id, KnowledgeUpdate(name="Updated"))
    assert updated.name == "Updated"


def test_delete_knowledge():
    created = knowledge_crud.create(
        KnowledgeCreate(
            name="To delete", description="Will be deleted", owner_id="user_del"
        )
    )

    success = knowledge_crud.delete(created.id)
    assert success is True

    not_found = knowledge_crud.get(created.id)
    assert not_found is None
