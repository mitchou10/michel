# tests/test_knowledge_router.py

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rag.api.factory.crud import knwoledge_crud
from shared.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeUpdate,
    KnowledgeToCreate,
)
from rag.api.routes.knowledge import knowledge_router


# Création d'un CRUD factice en mémoire
class FakeCrud:
    def __init__(self):
        self.store: dict[str, KnowledgeBase] = {}

    def get(self, _id: str):
        return self.store.get(_id)

    def create(self, data: KnowledgeCreate):
        kb = KnowledgeBase(**data.model_dump())
        self.store[kb.id] = kb
        return kb

    def update(self, _id: str, obj_in: KnowledgeUpdate):
        existing = self.store.get(_id)
        if not existing:
            return None
        updated = existing.model_copy(update=obj_in.model_dump(exclude_none=True))
        self.store[_id] = updated
        return updated

    def delete(self, _id: str):
        return self.store.pop(_id, None) is not None


@pytest.fixture(autouse=True)
def override_crud():
    # on remplace la dépendance globale knwoledg_crud par FakeCrud
    fake = FakeCrud()
    monkey = pytest.MonkeyPatch()
    monkey.setattr(knwoledge_crud, "get", fake.get)
    monkey.setattr(knwoledge_crud, "create", fake.create)
    monkey.setattr(knwoledge_crud, "update", fake.update)
    monkey.setattr(knwoledge_crud, "delete", fake.delete)
    yield
    monkey.undo()


@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(knowledge_router)
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def test_crud_flow(client):
    # 📌 GET non existant -> 404
    resp = client.get("/knowledge/nonexistent")
    assert resp.status_code == 404

    # 📝 CREATE
    payload = {"owner_id": "ownerX", "field": "value"}
    payload = KnowledgeToCreate(
        name="dada", description="dsqds", owner_id="titi"
    ).model_dump()
    resp = client.post("/knowledge/", json=payload)
    assert resp.status_code == 201
    created = KnowledgeBase.model_validate(resp.json())
    assert created.owner_id == payload["owner_id"]
    item_id = created.id

    # 🔍 READ existant
    resp = client.get(f"/knowledge/{item_id}")
    assert resp.status_code == 200
    assert resp.json() == created.model_dump()

    # 🔄 UPDATE
    update_payload = {"name": "newvalue"}
    resp = client.put(f"/knowledge/{item_id}", json=update_payload)
    assert resp.status_code == 200
    updated = KnowledgeBase.model_validate(resp.json())
    assert updated.name == "newvalue"

    # 🗑 DELETE
    resp = client.delete(f"/knowledge/{item_id}")
    assert resp.status_code == 200
    deleted = KnowledgeBase.model_validate(resp.json())
    assert deleted.id == item_id

    # 📌 GET après suppression -> 404
    resp = client.get(f"/knowledge/{item_id}")
    assert resp.status_code == 404


def test_update_delete_404(client):
    # update non existant
    resp = client.put("/knowledge/zzz", json={"field": "x"})
    assert resp.status_code == 404

    # delete non existant
    resp = client.delete("/knowledge/zzz")
    assert resp.status_code == 404
