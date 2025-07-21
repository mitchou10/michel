from fastapi import APIRouter, HTTPException
from typing import List, Literal
from rag.api.factory.llm import client_openai, MODEL_NAME
from rag.api.factory.crud import document_crud, knowledge_crud, question_answer_crud
from rag.api.factory.collection import collection_manager
from shared.database.schemas.metadatas.schema import (
    REGISTRY,
    ResponseEnrich,
    QAPairs,
    Summary,
)
from shared.database.schemas.documents.schema import DocumentCreate
from shared.database.schemas.question_answers.schema import QuestionAnswerCreate
from rag.core.document.metadata import EnrichDocument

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
async def extract_metadatas_document(
    doc_id: str,
    metadatas: List[Literal["QAPairs", "Summary", "KeywordsTopic"]] = [],
    save: bool = False,
):
    # Validation manuelle si tu veux une gestion plus explicite
    invalid = [m for m in metadatas if m not in REGISTRY]
    if invalid:
        raise HTTPException(
            status_code=400, detail=f"Invalid metadata types: {invalid}"
        )
    documents = document_crud.search(query=doc_id, fields=["source_id", "id"])

    if not len(documents):
        raise HTTPException(status_code=404, detail=f"Documents not found: {invalid}")

    texts: List[str] = [doc.content for doc in documents]
    selected_schemas = [REGISTRY[m] for m in metadatas]
    results = await enricher.process(texts, metadata_schema=selected_schemas)
    results = [ResponseEnrich.model_validate(result) for result in results]

    if save:
        for result, doc in zip(results, documents):
            for meta in result.metadata:
                knowledge = knowledge_crud.get(doc.knowledge_id)
                collection_name = f"{meta}-{knowledge.name}"
                related_knowledges = knowledge_crud.search(
                    query=doc.knowledge_id, fields=["source_id"]
                )
                knowledge_id = None
                if related_knowledges:
                    knowledge_id = related_knowledges[0].id

                model = result.metadata[meta]
                if isinstance(model, QAPairs):
                    questions = [qa.question for qa in model.qa_pairs]
                    vectors = await collection_manager.aget_vector(documents=questions)
                    related_document = [
                        DocumentCreate(
                            knowledge_id=knowledge_id,
                            owner_id=doc.owner_id,
                            title=doc.title,
                            content=f"{qa.question}\n {qa.answer}",
                            vector=vector,
                            source_id=doc.id
                        )
                        for vector, qa in zip(vectors, model.qa_pairs)
                    ]
                    for qa in model.qa_pairs:
                        question_answer_crud.create(obj_in=QuestionAnswerCreate(knowledge_id=knowledge_id,
                                                                                owner_id=doc.owner_id,
                                                                                question=qa.question,
                                                                                answer=qa.answer,
                                                                                source_id=doc.id))
                elif isinstance(model, Summary):
                    vectors = await collection_manager.aget_vector(
                        documents=[model.summary]
                    )
                    related_document = [
                        DocumentCreate(
                            knowledge_id=knowledge_id,
                            owner_id=doc.owner_id,
                            title=doc.title,
                            content=model.summary,
                            vector=vectors[0],
                        )
                    ]

                await collection_manager.aadd_documents(
                    collection_name=collection_name, documents=related_document
                )
                for docu in related_document:
                    document_crud.create(obj_in=docu)
    return results
