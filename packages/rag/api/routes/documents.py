from fastapi import APIRouter, HTTPException, status
from rag.api.factory.crud import document_crud
from shared.database.schemas.documents.schema import (
    DocumentBase,
    DocumentUpdate,
    DocumentCreate,
    DocumentToCreate,
)


document_router = APIRouter(prefix="/document", tags=[DocumentBase.__name__])


@document_router.get("/{item_id}", response_model=DocumentBase)
async def read(item_id: str):
    item = document_crud.get(_id=item_id)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{DocumentBase.__name__} '{item_id}' not found"
        )
    return item


@document_router.post(
    "/", response_model=DocumentBase, status_code=status.HTTP_201_CREATED
)
async def create(payload: DocumentToCreate):
    payload = DocumentCreate(**payload.model_dump())
    return document_crud.create(payload)


@document_router.put("/{item_id}", response_model=DocumentBase)
async def update(item_id: str, payload: DocumentUpdate):
    item = document_crud.update(_id=item_id, obj_in=payload)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{DocumentBase.__name__} not found"
        )
    return item


@document_router.delete("/{item_id}", response_model=DocumentBase)
async def delete(item_id: str):
    result = document_crud.get(_id=item_id)
    success = document_crud.delete(_id=item_id)
    if not success:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{DocumentBase.__name__} {item_id} not found"
        )
    return result
