# tests/test_document_router.py

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rag.api.routes.documents import document_router  # adapte selon l'emplacement
from rag.api.factory.crud import document_crud
from shared.database.schemas.documents.schema import (
    DocumentBase,
    DocumentToCreate,
    DocumentUpdate,
)


class FakeDocumentCrud:
    def __init__(self):
        self.store: dict[str, DocumentBase] = {}

    def get(self, _id: str):
        return self.store.get(_id)

    def create(self, payload: DocumentUpdate):
        doc = DocumentBase(**payload.model_dump())
        self.store[doc.id] = doc
        return doc

    def update(self, _id: str, obj_in: DocumentUpdate):
        existing = self.store.get(_id)
        if not existing:
            return None
        updated = existing.model_copy(update=obj_in.model_dump(exclude_none=True))
        self.store[_id] = updated
        return updated

    def delete(self, _id: str):
        return self.store.pop(_id, None) is not None


@pytest.fixture(autouse=True)
def override_document_crud(monkeypatch):
    fake = FakeDocumentCrud()
    monkeypatch.setattr(document_crud, "get", fake.get)
    monkeypatch.setattr(document_crud, "create", fake.create)
    monkeypatch.setattr(document_crud, "update", fake.update)
    monkeypatch.setattr(document_crud, "delete", fake.delete)
    yield


@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(document_router)
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def test_crud_lifecycle(client):
    # Lire un document inexistant
    resp = client.get("/document/nonexistent")
    assert resp.status_code == 404

    # Création
    payload = DocumentToCreate(
        knowledge_id="111", owner_id="111", title="test"
    ).model_dump()
    resp = client.post("/document/", json=payload)
    assert resp.status_code == 201
    created = DocumentBase.model_validate(resp.json())
    assert created.owner_id == "111"
    doc_id = created.id

    # Lecture
    resp = client.get(f"/document/{doc_id}")
    assert resp.status_code == 200
    assert resp.json() == created.model_dump()

    # Mise à jour
    update_payload = {"title": "newval"}  # adapte selon tes champs
    resp = client.put(f"/document/{doc_id}", json=update_payload)
    assert resp.status_code == 200
    updated = DocumentBase.model_validate(resp.json())
    assert updated.title == "newval"

    # Suppression
    resp = client.delete(f"/document/{doc_id}")
    assert resp.status_code == 200
    deleted = DocumentBase.model_validate(resp.json())
    assert deleted.id == doc_id

    # Lecture après suppression
    resp = client.get(f"/document/{doc_id}")
    assert resp.status_code == 404


def test_update_and_delete_not_found(client):
    resp = client.put("/document/xxx", json={"field1": "foo"})
    assert resp.status_code == 404

    resp = client.delete("/document/xxx")
    assert resp.status_code == 404
