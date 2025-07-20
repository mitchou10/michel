from fastapi import APIRouter, HTTPException
from typing import List, Literal
from rag.api.factory.llm import client_openai, MODEL_NAME
from rag.api.factory.crud import document_crud
from rag.core.document.metadata import EnrichDocument, REGISTRY, ResponseEnrich

metatadata_router = APIRouter(prefix="/metadatas", tags=["Metadatas"])

enricher = EnrichDocument(client=client_openai, model_name=MODEL_NAME)


@metatadata_router.post("/", response_model=list[ResponseEnrich])
async def extract_metadatas(
    texts: List[str],
    metadatas: List[Literal["QAPairs", "Summary", "KeywordsTopic"]] = [],
):
    # Validation manuelle si tu veux une gestion plus explicite
    invalid = [m for m in metadatas if m not in REGISTRY]
    if invalid:
        raise HTTPException(
            status_code=400, detail=f"Invalid metadata types: {invalid}"
        )

    # Mapper les noms aux classes Pydantic
    selected_schemas = [REGISTRY[m] for m in metadatas]
    results = await enricher.process(texts, metadata_schema=selected_schemas)
    return results


@metatadata_router.post("/{doc_id}", response_model=list[ResponseEnrich])
async def extract_metadatas_documents(
    doc_id: str,
    metadatas: List[Literal["QAPairs", "Summary", "KeywordsTopic"]] = [],
):
    # Validation manuelle si tu veux une gestion plus explicite
    invalid = [m for m in metadatas if m not in REGISTRY]
    if invalid:
        raise HTTPException(
            status_code=400, detail=f"Invalid metadata types: {invalid}"
        )
    documents = document_crud.search(query=doc_id, fields=["source_id"])
    if not len(documents):
        raise HTTPException(status_code=404, detail=f"Documents not found: {invalid}")

    texts: List[str] = [doc.content for doc in documents]
    selected_schemas = [REGISTRY[m] for m in metadatas]
    results = await enricher.process(texts, metadata_schema=selected_schemas)
    # TODO: add possibility to save into db, dbv
    return results
