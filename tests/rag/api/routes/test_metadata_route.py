import pytest

from rag.api.factory.crud import document_crud
from rag.api.routes.knowledge import create
from shared.database.schemas.documents.schema import DocumentCreate
from shared.database.schemas.knowledge.schema import KnowledgeToCreate


@pytest.mark.asyncio
async def test_extract_metadatas():
    from rag.api.routes.metadatas import extract_metadatas, ResponseEnrich

    result = await extract_metadatas(
        texts=["Je m'appel Laurent, ingnénieur en informatique"], metadatas=["QAPairs"]
    )
    for item in result:
        ResponseEnrich.model_validate(item)


@pytest.mark.asyncio
async def test_extract_no_metadatas():
    from rag.api.routes.metadatas import (
        extract_metadatas,
        HTTPException,
    )

    with pytest.raises(HTTPException):
        await extract_metadatas(
            texts=["Je m'appel Laurent, ingnénieur en informatique"],
            metadatas=["QAPai"],
        )


@pytest.mark.asyncio
async def test_extract_metadatas_document():
    from rag.api.routes.metadatas import extract_metadatas_document, ResponseEnrich

    knwoledge = await create(
        payload=KnowledgeToCreate(name="test", description="test", owner_id="test")
    )

    text = """
    Johann Carl Friedrich Gauß Écouter; traditionnellement transcrit Gauss en français ; Carolus Fridericus Gauss en latin), né le 30 avril 1777 à Brunswick et mort le 23 février 1855 à Göttingen, est un mathématicien, astronome et physicien allemand. Il a apporté de très importantes contributions à ces trois domaines. Surnommé « le prince des mathématiciens », il est considéré comme l'un des plus grands mathématiciens de tous les temps."""  # noqa 501
    document = document_crud.create(
        obj_in=DocumentCreate(
            knowledge_id=knwoledge.id,
            owner_id=knwoledge.owner_id,
            title="",
            content=text,
            file_url="",
        )
    )
    result = await extract_metadatas_document(
        doc_id=document.id, metadatas=["QAPairs", 'Summary'], save=True
    )
    for res in result:
        assert isinstance(res, ResponseEnrich)
    



@pytest.mark.asyncio
async def test_extract_no_metadatas_document():
    from rag.api.routes.metadatas import extract_metadatas_document, HTTPException


    with pytest.raises(HTTPException):
        await extract_metadatas_document(
            doc_id="document.id", metadatas=["QAPair"], save=True
        )

    with pytest.raises(HTTPException):
        await extract_metadatas_document(
            doc_id="document.id", metadatas=["QAPairs"], save=True
        )
