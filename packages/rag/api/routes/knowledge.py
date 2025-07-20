from fastapi import APIRouter, HTTPException, status
from rag.api.factory.crud import knowledge_crud
from rag.api.factory.collection import collection_manager
from shared.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeToCreate,
    KnowledgeUpdate,
)


knowledge_router = APIRouter(prefix="/knowledge", tags=[KnowledgeBase.__name__])


@knowledge_router.get("/{item_id}", response_model=KnowledgeBase)
async def read(item_id: str):
    item = knowledge_crud.get(_id=item_id)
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
    if collection_manager.collection_exists(payload.name):
        raise HTTPException(status_code=403, detail="Recreate collection not allowed")
    collection_manager.create_collection(name=payload.name)
    return knowledge_crud.create(payload)


@knowledge_router.put("/{item_id}", response_model=KnowledgeBase)
async def update(item_id: str, payload: KnowledgeUpdate):
    item = knowledge_crud.update(_id=item_id, obj_in=payload)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{KnowledgeBase.__name__} not found"
        )
    return item


@knowledge_router.delete("/{item_id}", response_model=KnowledgeBase)
async def delete(item_id: str):
    result = knowledge_crud.get(_id=item_id)
    success = knowledge_crud.delete(_id=item_id)
    if not success:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{KnowledgeBase.__name__} {item_id} not found"
        )
    collection_manager.delete_collection(name=result.name)
    return result
