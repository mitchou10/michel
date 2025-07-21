import pytest
from rag.api.factory.collection import collection_manager
from rag.api.factory.crud import knowledge_crud
from shared.database.schemas.knowledge.schema import KnowledgeCreate
from rag.api.routes.query import query_collection, HTTPException, query_collections


@pytest.mark.asyncio
async def test_query_collection():
    queries = ["test", "tes"]
    knowledge = knowledge_crud.create(
        obj_in=KnowledgeCreate(name="test", description="test", owner_id="test")
    )
    collection_manager.create_collection(name=knowledge.name)

    result = await query_collection(knowledge_id=knowledge.id, queries=queries, k=2)
    assert len(result) == len(queries)


@pytest.mark.asyncio
async def test_query_no_collection():

    with pytest.raises(HTTPException):
        await query_collection(knowledge_id="knowledge.id", queries=["test"], k=2)


@pytest.mark.asyncio
async def test_query_collections():
    queries = ["test", "tes"]
    knowledge_ids = []
    for i in range(2):
        knowledge = knowledge_crud.create(
            obj_in=KnowledgeCreate(
                name=f"test-{i}", description="test", owner_id="test"
            )
        )
        collection_manager.create_collection(name=knowledge.name)
        knowledge_ids.append(knowledge.id)

    result = await query_collections(knowledge_ids=knowledge_ids, queries=queries, k=2)
    assert len(result) == len(knowledge_ids)


@pytest.mark.asyncio
async def test_query_no_collections():
    queries = ["test", "tes"]
    knowledge_ids = ["dsqdq", "dqsdq"]
    with pytest.raises(HTTPException):
        await query_collections(knowledge_ids=knowledge_ids, queries=queries, k=2)
