from fastapi import APIRouter, HTTPException, status
from rag.api.factory.crud import knwoledge_crud
from shared.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeToCreate,
    KnowledgeUpdate,
)


knowledge_router = APIRouter(prefix="/knowledge", tags=[KnowledgeBase.__name__])


@knowledge_router.get("/{item_id}", response_model=KnowledgeBase)
async def read(item_id: str):
    item = knwoledge_crud.get(_id=item_id)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{KnowledgeBase.__name__} '{item_id}' not found"
        )
    return item


@knowledge_router.post(
    "/", response_model=KnowledgeBase, status_code=status.HTTP_201_CREATED
)
async def create(payload: KnowledgeToCreate):
    payload = KnowledgeCreate(**payload.model_dump())
    return knwoledge_crud.create(payload)


@knowledge_router.put("/{item_id}", response_model=KnowledgeBase)
async def update(item_id: str, payload: KnowledgeUpdate):
    item = knwoledge_crud.update(_id=item_id, obj_in=payload)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{KnowledgeBase.__name__} not found"
        )
    return item


@knowledge_router.delete("/{item_id}", response_model=KnowledgeBase)
async def delete(item_id: str):
    result = knwoledge_crud.get(_id=item_id)
    success = knwoledge_crud.delete(_id=item_id)
    if not success:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{KnowledgeBase.__name__} {item_id} not found"
        )
    return result
