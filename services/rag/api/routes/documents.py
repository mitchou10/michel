from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from services.database.schemas.documents.schema import (
    DocumentBase,
    DocumentCreate,
    DocumentUpdate,
)
from services.database.schemas.documents_store.schema import VectorBase
from services.rag.api.factory import (
    collection_manager,
    document_crud,
    file_connector,
    knowledge_crud,
)

document_router = APIRouter(tags=["Document"])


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
    knowledge = knowledge_crud.get(_id=knowledge_id)

    if knowledge_id is not None and knowledge_id.strip() != "":
        if knowledge is None:
            raise HTTPException(status_code=404, detail=f"{knowledge_id} is not found")

    knowledge_name_set = True if knowledge else False

    path = file_connector.create(f"{owner_id}-{file.filename}", file_path)

    main_document = DocumentCreate(
        owner_id=owner_id,
        title=title,
        knowledge_id=knowledge_id,
        description=description,
        file_url=str(path),
    )
    if knowledge_name_set:
        docs: list[VectorBase] = []
        docs = await collection_manager.aadd_documents(
            collection_name=knowledge.name, documents=docs
        )
        next_doc_id = None
        for doc in reversed(docs):
            document_crud.create(
                obj_in=DocumentCreate(
                    id=doc.id,
                    knowledge_id=knowledge_id,
                    owner_id=owner_id,
                    title=main_document.title,
                    content=doc.content,
                    tags=doc.tags,
                    topics=doc.topics,
                    extras=doc.extras,
                    is_archived=doc.is_archived,
                    source_id=main_document.id,
                    next_doc_id=next_doc_id,
                    vector=doc,
                )
            )
            next_doc_id = doc.id

    return document_crud.create(main_document)


@document_router.put("/document/{id}", response_model=DocumentBase)
async def update(id: str, payload: DocumentUpdate) -> DocumentBase:
    if payload.knowledge_id is not None:
        knowledge = knowledge_crud.get(_id=payload.knowledge_id)
        if knowledge is None:
            raise HTTPException(
                status_code=404, detail=f"{payload.knowledge_id} is not found"
            )

    updated = document_crud.update(_id=id, obj_in=payload)
    if updated is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Document {id} not found"
        )
    return updated


@document_router.delete(
    "/document/{id}",
    response_model=DocumentBase,
)
async def delete(id: str) -> DocumentBase:
    to_delete = document_crud.get(_id=id)
    deleted = document_crud.delete(_id=id)

    # delete with db vector connector and maybe cascade if needed
    if not deleted:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Document {id} not found"
        )
    documents_to_delete = document_crud.search(query=id, fields=["source_id"])
    knowledge = knowledge_crud.get(_id=to_delete.knowledge_id)
    for doc in documents_to_delete:
        document_crud.delete(_id=doc.id)
    collection_manager.delete_documents(
        collection=knowledge.name, docs_id=[doc.id for doc in documents_to_delete]
    )
    return to_delete
