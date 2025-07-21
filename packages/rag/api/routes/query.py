import asyncio
from fastapi import APIRouter, HTTPException, status
from rag.api.factory.crud import knowledge_crud
from rag.api.factory.collection import collection_manager

from shared.database.schemas.documents.schema import (
    DocumentBase,
)


query_router = APIRouter(prefix="/query", tags=["Query"])


@query_router.post("/collection", response_model=list[list[tuple[DocumentBase, float]]])
async def query_collection(knowledge_id: str, queries: list[str], k: int = 2):

    knowledge = knowledge_crud.get(knowledge_id)
    if not knowledge:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{knowledge_id} not found")

    if not collection_manager.collection_exists(knowledge.name):
        knowledge_crud.delete(knowledge.id)
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{knowledge.name} not found")

    vectors = await collection_manager.aget_vector(documents=queries)
    docs = await asyncio.gather(
        *[
            collection_manager.aquery(collection=knowledge.name, query=vector, k=k)
            for vector in vectors
        ]
    )

    # id query hash of the query
    # Evaluation
    return docs


@query_router.post(
    "/collections", response_model=dict[str, list[list[tuple[DocumentBase, float]]]]
)
async def query_collections(knowledge_ids: list[str], queries: list[str], k: int = 2):
    for knowledge_id in knowledge_ids:
        knowledge = knowledge_crud.get(knowledge_id)
        if not knowledge:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"{knowledge_id} not found")

        if not collection_manager.collection_exists(knowledge.name):
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, f"{knowledge.name} not found"
            )
    default_dict = {}
    for knowledge_id in knowledge_ids:
        default_dict[knowledge_id] = await query_collection(
            knowledge_id=knowledge_id, queries=queries, k=k
        )

    return default_dict
