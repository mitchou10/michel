from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from services.database.schemas.documents.crud import DocumentCrud
from services.database.schemas.documents.schema import (
    DocumentBase,
    DocumentCreate,
    DocumentUpdate,
)

document_router = APIRouter(tags=["Document"])
document_crud = DocumentCrud()


@document_router.get("/document/{id}", response_model=DocumentBase)
async def read(id: str) -> DocumentBase:
    document = document_crud.get(_id=id)
    if document is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Document {id} not found"
        )
    return document


@document_router.post(
    "/document/{owner_id}",
    response_model=DocumentBase,
    status_code=status.HTTP_201_CREATED,
)
async def create(
    owner_id: str,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(None),
    knowledge_id: str = Form(None),
):
    # Save file to disk (or buffer) if needed
    contents = await file.read()

    # 👇 Exemple : sauvegarde temporaire (tu peux personnaliser)
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(contents)

    # Crée le document (ajuste selon tes champs)
    document = DocumentCreate(
        owner_id=owner_id,
        title=title,
        knowledge_id=knowledge_id,
        description=description,
        file_url=file_path,
    )

    return document_crud.create(document)


@document_router.put("/document/{id}", response_model=DocumentBase)
async def update(id: str, payload: DocumentUpdate) -> DocumentBase:
    updated = document_crud.update(_id=id, data=payload)
    if updated is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Document {id} not found"
        )
    return updated


@document_router.delete("/document/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(id: str):
    deleted = document_crud.delete(_id=id)
    # delete with db vector connector and maybe cascade if needed
    if not deleted:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Document {id} not found"
        )
