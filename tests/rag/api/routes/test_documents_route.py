# tests/test_document_router.py

import pytest
from tempfile import SpooledTemporaryFile
from fastapi import UploadFile
import json
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rag.api.routes.documents import document_router, create, read, HTTPException, search
from rag.api.factory.crud import knowledge_crud, document_crud
from rag.api.factory.collection import collection_manager
from shared.database.schemas.knowledge.schema import KnowledgeCreate
from shared.database.schemas.documents.schema import DocumentCreate


@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(document_router)
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def test_get_no_found(client):
    resp = client.get("/document/nonexistent")
    assert resp.status_code == 404

@pytest.mark.asyncio
async def test_read_not_found_document():
    with pytest.raises(HTTPException):
        await read('eazeaze')

@pytest.mark.asyncio
async def test_read_document():
    knowledge = knowledge_crud.create(obj_in=KnowledgeCreate(name="test", description="", owner_id="test"))
    expected_document = document_crud.create(obj_in=DocumentCreate(knowledge_id=knowledge.id,
                                                                   owner_id="test", title='test'))
    document = await read(expected_document.id)
    assert expected_document == document

@pytest.mark.asyncio
async def test_create_document():
    # Création

    with open("../tests/assets/pdf/exo7-Cours-de-mathématiques-page40.pdf", "rb") as f:
        temp = SpooledTemporaryFile()
        temp.write(f.read())
        temp.seek(0)
        upload_file = UploadFile(filename="test.pdf", file=temp)

        # Simuler qu'un knowledge existe déjà dans la base
        # Tu dois créer ce knowledge manuellement ou via un appel à l'API
        knowledge = knowledge_crud.create(
            obj_in=KnowledgeCreate(name="data", owner_id="user-123", description="test")
        )
        collection_manager.create_collection(name=knowledge.name)

        result = await create(
            file=upload_file,
            knowledge_id=knowledge.id,
            owner_id="user-123",
            topics=json.dumps(["test", "demo"]),
            tags=json.dumps(["important"]),
            extras=json.dumps({"type": "test-file"}),
        )
        assert result.owner_id == "user-123"
        assert result.knowledge_id == knowledge.id
        assert result.file_url is not None
        with pytest.raises(HTTPException):
            await create(file=upload_file,
            knowledge_id="knowledge.id",
            owner_id="user-123",
            topics=json.dumps(["test", "demo"]),
            tags=json.dumps(["important"]),
            extras=json.dumps({"type": "test-file"}),)

@pytest.mark.asyncio
async def test_search_document():
    assert await search(knowledge_id="", query="dqdq", fields=["source_id"]) == []

# def test_crud_lifecycle(client):

#     # Création

#     with open("../tests/assets/pdf/exo7-Cours-de-mathématiques-page40.pdf", "rb") as f:
#         file_payload = {"file": ("test.txt", f, "text/plain")}

#         # Simuler qu'un knowledge existe déjà dans la base
#         # Tu dois créer ce knowledge manuellement ou via un appel à l'API
#         knowledge = knowledge_crud.create(
#             obj_in=KnowledgeCreate(name="data", owner_id="user-123", description="test")
#         )
#         collection_manager.create_collection(name=knowledge.name)

#         data = {
#             "owner_id": "user-123",
#             "knowledge_id": knowledge.id,
#             "topics": json.dumps(["test", "demo"]),
#             "tags": json.dumps(["important"]),
#             "extras": json.dumps({"type": "test-file"}),
#         }

#         response = client.post("/document/", files=file_payload, data=data)

#     assert response.status_code == 201
#     json_resp = response.json()
#     assert "id" in json_resp
#     assert json_resp["owner_id"] == "user-123"
#     assert json_resp["title"] == ""  # si tu le laisses vide
#     #######################################

#     payload = DocumentToCreate(
#         knowledge_id="111", owner_id="111", title="test"
#     ).model_dump()
#     resp = client.post("/document/", json=payload)
#     assert resp.status_code == 201
#     created = DocumentBase.model_validate(resp.json())
#     assert created.owner_id == "111"
#     doc_id = created.id

#     # Lecture
#     resp = client.get(f"/document/{doc_id}")
#     assert resp.status_code == 200
#     assert resp.json() == created.model_dump()

#     # Mise à jour
#     update_payload = {"title": "newval"}  # adapte selon tes champs
#     resp = client.put(f"/document/{doc_id}", json=update_payload)
#     assert resp.status_code == 200
#     updated = DocumentBase.model_validate(resp.json())
#     assert updated.title == "newval"

#     # Suppression
#     resp = client.delete(f"/document/{doc_id}")
#     assert resp.status_code == 200
#     deleted = DocumentBase.model_validate(resp.json())
#     assert deleted.id == doc_id

#     # Lecture après suppression
#     resp = client.get(f"/document/{doc_id}")
#     assert resp.status_code == 404


def test_update_and_delete_not_found(client):
    resp = client.put("/document/xxx", json={"field1": "foo"})
    assert resp.status_code == 404

    resp = client.delete("/document/xxx")
    assert resp.status_code == 404
