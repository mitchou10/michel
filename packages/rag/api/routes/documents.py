import tempfile
from fastapi import APIRouter, HTTPException, status
from fastapi import UploadFile, File, Form
from typing import Optional
from rag.api.factory.crud import document_crud, knowledge_crud
from rag.api.factory.collection import collection_manager
from rag.api.factory.loader import loader
from rag.core.document.pipeline import PipelineDocument

from shared.database.schemas.documents.schema import (
    DocumentBase,
    DocumentUpdate,
)


document_router = APIRouter(prefix="/document", tags=[DocumentBase.__name__])

pipeline = PipelineDocument(
    crud=document_crud, collection_manager=collection_manager, loader=loader
)


@document_router.get("/{item_id}", response_model=DocumentBase)
async def read(item_id: str):
    item = document_crud.get(_id=item_id)
    if not item:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"{DocumentBase.__name__} '{item_id}' not found"
        )
    return item


@document_router.post("/", response_model=DocumentBase)
async def create(
    file: UploadFile = File(...),
    knowledge_id: Optional[str] = Form(...),
    owner_id: str = Form(...),
    topics: Optional[str] = Form(None),  # JSON string if needed
    tags: Optional[str] = Form(None),  # JSON string if needed
    extras: Optional[str] = Form(None),
):
    # Vérifie l'existence de la connaissance
    knowledge = knowledge_crud.get(knowledge_id)

    if knowledge is None:
        raise HTTPException(
            status_code=404, detail=f"Knowledge ID {knowledge_id} not found"
        )
    # Parsing des champs JSON
    # parsed_topics = json.loads(topics) if topics else []
    # parsed_tags = json.loads(tags) if tags else []
    # parsed_extras = json.loads(extras) if extras else {}

    # Sauvegarde temporaire du fichier
    with tempfile.NamedTemporaryFile(
        delete=False, suffix=f"_{file.filename}"
    ) as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_path = tmp_file.name

    # Pipeline : traitement du document
    main_doc, _ = await pipeline.process(
        knowledge_id=knowledge.id,
        collection_name=knowledge.name,
        owner_id=owner_id,
        path=tmp_path,
        # topics=parsed_topics,
        # tags=parsed_tags,
        # extras=parsed_extras,
    )

    return main_doc


@document_router.put("/{item_id}", response_model=DocumentBase)
async def update(item_id: str, payload: DocumentUpdate):
    if not knowledge_crud.get(payload.knowledge_id):
        raise HTTPException(status_code=404, detail=f"{payload.knowledge_id} not found")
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

    knowledge = knowledge_crud.get(result.knowledge_id)
    if knowledge:
        collection_manager.delete_documents(
            collection=knowledge.name, docs_id=[result.id]
        )

    for doc in document_crud.search(query=item_id, fields=["source_id"]):
        if document_crud.get(doc.id):
            document_crud.delete(doc.id)
            knowledge = knowledge_crud.get(doc.knowledge_id)
            if knowledge:
                collection_manager.delete_documents(
                    collection=knowledge.name, docs_id=[doc.id]
                )
    return result


@document_router.post("/query", response_model=list[tuple[DocumentBase, float]])
async def query(knowledge_id: str, query: str, k: int = 2):
    knowledge = knowledge_crud.get(knowledge_id)
    if not knowledge:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{knowledge_id} not found")

    if not collection_manager.collection_exists(knowledge.name):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{knowledge.name} not found")

    vectors = await collection_manager.aget_vector(documents=[query])
    docs = collection_manager.query(
        collection=knowledge.name, query_vec=vectors[0], k=k
    )

    return docs


@document_router.post("/search", response_model=list[DocumentBase])
async def search(knowledge_id: str, query: str, fields: list[str]):
    docs = document_crud.search(query=query, fields=fields)
    return [doc for doc in docs if doc.knowledge_id == knowledge_id]
