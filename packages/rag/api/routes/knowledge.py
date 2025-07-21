from fastapi import APIRouter, HTTPException, status
from rag.api.factory.crud import knowledge_crud
from rag.api.factory.collection import collection_manager
from shared.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeToCreate,
    KnowledgeUpdate,
)
from shared.database.schemas.metadatas.schema import REGISTRY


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
    target_payload = KnowledgeCreate(**payload.model_dump())
    related_collection_name = []
    for key in REGISTRY:
        name = f"{key}-{payload.name}"
        related_collection_name.append(name)

    if collection_manager.collection_exists(payload.name):
        for collection_name in related_collection_name:
            if collection_manager.collection_exists(collection_name):
                collection_manager.delete_collection(name=collection_name)
        raise HTTPException(status_code=403, detail="Recreate collection not allowed")
    collection_manager.create_collection(name=payload.name)
    target_collection = knowledge_crud.create(target_payload)
    for collection_name in related_collection_name:
        tmp_knowledge = payload.model_copy()
        tmp_knowledge.name = collection_name
        tmp_knowledge.source_id = target_collection.id
        knowledge_crud.create(KnowledgeCreate(**tmp_knowledge.model_dump()))
        if not collection_manager.collection_exists(collection_name):
            collection_manager.create_collection(name=collection_name)

    return target_collection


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
    result_related_collections = knowledge_crud.search(
        query=item_id, fields=["source_id"]
    )
    for collection in result_related_collections:
        if collection_manager.collection_exists(collection.name):
            collection_manager.delete_collection(collection.name)
    collection_manager.delete_collection(name=result.name)
    return result
