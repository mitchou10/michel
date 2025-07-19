from fastapi import APIRouter, HTTPException, status

from services.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeUpdate,
)
from services.rag.api.factory import collection_manager, knowledge_crud

knowledge_router = APIRouter(tags=["Knowledge"])


@knowledge_router.get("/knowledge/{id}", response_model=KnowledgeBase)
async def read(id: str) -> KnowledgeBase:
    knowledge = knowledge_crud.get(_id=id)

    if knowledge is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge {id} not found",
        )
    collection_exist = collection_manager.collection_exists(name=knowledge.name)
    if not collection_exist:
        knowledge_crud.delete(_id=knowledge.id)
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge {id} found but collection {knowledge.name} is found and delete",
        )

    return knowledge


@knowledge_router.post(
    "/knowledge/{owner_id}",
    response_model=KnowledgeBase,
    status_code=status.HTTP_201_CREATED,
)
async def create(owner_id: str, payload: KnowledgeUpdate) -> KnowledgeBase:
    knowledge = KnowledgeCreate(owner_id=owner_id, **payload.model_dump())
    if not collection_manager.collection_exists(knowledge.name):
        collection_manager.create_collection(name=knowledge.name)

    return knowledge_crud.create(knowledge)


@knowledge_router.put("/knowledge/{id}", response_model=KnowledgeBase)
async def update(id: str, payload: KnowledgeUpdate) -> KnowledgeBase:
    updated = knowledge_crud.update(_id=id, data=payload)
    if updated is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Knowledge {id} not found"
        )
    return updated


@knowledge_router.delete("/knowledge/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(id: str):
    knowledge = knowledge_crud.get(id)
    if knowledge:
        collection_manager.delete_collection(name=knowledge.name)
    deleted = knowledge_crud.delete(_id=id)

    # delete with db vector connector and delete all related document of the db
    if not deleted:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Knowledge {id} not found"
        )
