import io

import pytest
from fastapi import HTTPException
from starlette.datastructures import UploadFile

from services.database.schemas.documents.schema import DocumentCreate
from services.database.schemas.knowledge.schema import KnowledgeCreate
from services.rag.api.factory import (
    collection_manager,
    document_crud,
    file_connector,
    knowledge_crud,
)
from services.rag.api.routes.documents import create, delete, read


@pytest.mark.asyncio
async def test_read_document_found():
    # Créer une base de connaissance
    knowledge = knowledge_crud.create(
        obj_in=KnowledgeCreate(name="k-123", description="", owner_id="user-1")
    )

    # Créer un document lié
    document = document_crud.create(
        obj_in=DocumentCreate(
            knowledge_id=knowledge.id,
            owner_id="user-123",
            title="title",
        )
    )

    # S'assurer que la collection existe
    collection_manager.create_collection(knowledge.name)

    # Appeler directement la fonction FastAPI (sans HTTP)
    result = await read(id=document.id)

    # Assert sur le résultat (instance de DocumentBase)
    assert result.id == document.id
    assert result.title == document.title
    knowledge_crud.delete(_id=knowledge.id)
    collection_manager.delete_collection(name=knowledge.name)
    document_crud.delete(document.id)


@pytest.mark.asyncio
async def test_read_document_not_found():
    with pytest.raises(HTTPException):
        await read(id="document.id")


@pytest.mark.asyncio
async def test_create_document_function_success():

    # Arrange – crée une base de connaissance
    knowledge = knowledge_crud.create(
        obj_in=KnowledgeCreate(
            name="test-knowledge", description="desc", owner_id="user-123"
        )
    )

    collection_manager.create_collection(name=knowledge.name)

    # Simule un fichier UploadFile
    file_content = b"Contenu du fichier"
    fake_file = UploadFile(
        filename="test.txt", file=io.BytesIO(file_content), headers=None
    )
    if file_connector.get(f"{knowledge.owner_id}-test.txt"):
        file_connector.delete(f"{knowledge.owner_id}-test.txt")

    # Act – appelle la fonction
    result = await create(
        owner_id=knowledge.owner_id,
        file=fake_file,
        title="Titre",
        description="Description test",
        knowledge_id=knowledge.id,
    )

    # Assert
    assert result.title == "Titre"
    assert result.knowledge_id == knowledge.id
    assert result.file_url.endswith("test.txt")
    knowledge_crud.delete(_id=knowledge.id)
    collection_manager.delete_collection(name=knowledge.name)
    document_crud.delete(result.id)


@pytest.mark.asyncio
async def test_create_document_function_no_success():

    # Simule un fichier UploadFile
    file_content = b"Contenu du fichier"
    fake_file = UploadFile(
        filename="test.txt", file=io.BytesIO(file_content), headers=None
    )

    with pytest.raises(HTTPException):
        # Act – appelle la fonction
        await create(
            owner_id="knowledge.owner_id",
            file=fake_file,
            title="Titre",
            description="Description test",
            knowledge_id="fefe",
        )


@pytest.mark.asyncio
async def test_delete_document_function_no_success():

    with pytest.raises(HTTPException):
        # Act – appelle la fonction
        await delete(id="dsds")


@pytest.mark.asyncio
async def test_delete_document_function_success():
    knowledge = knowledge_crud.create(
        obj_in=KnowledgeCreate(name="k-123", description="", owner_id="user-1")
    )
    # Créer un document lié
    document = document_crud.create(
        obj_in=DocumentCreate(
            knowledge_id=knowledge.id,
            owner_id="user-123",
            title="title",
        )
    )

    # S'assurer que la collection existe
    collection_manager.create_collection(knowledge.name)

    for _ in range(5):
        document_crud.create(
            obj_in=DocumentCreate(
                knowledge_id=knowledge.id,
                owner_id="user-123",
                title="title",
                source_id=document.id,
            )
        )

    await delete(id=document.id)
    assert document_crud.search(query=document.id, fields=["source_id"]) == []
