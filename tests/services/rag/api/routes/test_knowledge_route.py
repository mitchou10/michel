import pytest

# Setup de l’app FastAPI pour test uniquement
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from services.database.schemas.knowledge.schema import KnowledgeBase
from services.rag.api.factory import collection_manager, knowledge_crud
from services.rag.api.routes.knowledge import (
    knowledge_router,  # 🔁 Remplace par ton vrai chemin
)

app = FastAPI()
app.include_router(knowledge_router)


@pytest.fixture
def client():
    return TestClient(app)


def test_read_knowledge_found(client, mocker):
    fake_knowledge = KnowledgeBase(
        id="abc123", name="test_collection", owner_id="user_1", description=""
    )

    # Mock retour de knowledge_crud.get
    mocker.patch.object(knowledge_crud, "get", return_value=fake_knowledge)
    mocker.patch.object(collection_manager, "collection_exists", return_value=True)

    response = client.get("/knowledge/abc123")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == "abc123"
    assert response.json()["name"] == "test_collection"


def test_read_knowledge_not_found(client, mocker):
    mocker.patch.object(knowledge_crud, "get", return_value=None)

    response = client.get("/knowledge/abc123")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"]


def test_read_knowledge_collection_missing(client, mocker):
    fake_knowledge = KnowledgeBase(
        id="abc123", name="test_collection", owner_id="user_1", description=""
    )

    mocker.patch.object(knowledge_crud, "get", return_value=fake_knowledge)
    mocker.patch.object(collection_manager, "collection_exists", return_value=False)
    mock_delete = mocker.patch.object(knowledge_crud, "delete")

    response = client.get("/knowledge/abc123")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "collection test_collection is found and delete" in response.json()["detail"]
    mock_delete.assert_called_once_with(_id="abc123")


def test_create_knowledge(client, mocker):
    payload = {"name": "my_collection"}
    owner_id = "user_1"
    fake_knowledge = KnowledgeBase(
        id="abc123", name="my_collection", owner_id=owner_id, description=""
    )

    mocker.patch.object(collection_manager, "collection_exists", return_value=False)
    mock_create_collection = mocker.patch.object(
        collection_manager, "create_collection"
    )
    mocker.patch.object(knowledge_crud, "create", return_value=fake_knowledge)

    response = client.post(f"/knowledge/{owner_id}", json=payload)

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["name"] == "my_collection"
    mock_create_collection.assert_called_once_with(name="my_collection")


def test_update_knowledge_success(client, mocker):
    payload = {"name": "updated_collection"}
    fake_updated = KnowledgeBase(
        id="abc123", name="updated_collection", owner_id="user_1", description=""
    )

    mocker.patch.object(knowledge_crud, "update", return_value=fake_updated)

    response = client.put("/knowledge/abc123", json=payload)

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["name"] == "updated_collection"


def test_update_knowledge_not_found(client, mocker):
    mocker.patch.object(knowledge_crud, "update", return_value=None)

    response = client.put("/knowledge/abc123", json={"name": "whatever"})

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"]


def test_delete_knowledge_success(client, mocker):
    fake_knowledge = KnowledgeBase(
        id="abc123", name="to_delete", owner_id="user_1", description=""
    )

    mocker.patch.object(knowledge_crud, "get", return_value=fake_knowledge)
    mocker.patch.object(collection_manager, "delete_collection")
    mocker.patch.object(knowledge_crud, "delete", return_value=True)

    response = client.delete("/knowledge/abc123")

    assert response.status_code == status.HTTP_204_NO_CONTENT


def test_delete_knowledge_not_found(client, mocker):
    mocker.patch.object(knowledge_crud, "get", return_value=None)
    mocker.patch.object(knowledge_crud, "delete", return_value=False)

    response = client.delete("/knowledge/abc123")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"]
