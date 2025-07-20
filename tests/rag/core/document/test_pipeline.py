import pytest
from rag.core.document.pipeline import PipelineDocument
from shared.database.schemas.documents.crud import DocumentCrud
from rag.core.docstore.registry.dummy_collection import DummyCollectionManager
from rag.core.document.loader.registry.unstructured_loader import UnstructuredLoader


@pytest.mark.asyncio
async def test_pipeline_document():
    collection_manager = DummyCollectionManager(client=None, embedding_model_name="zzz")
    collection_manager.create_collection(name="test")
    pipe = PipelineDocument(
        crud=DocumentCrud(),
        collection_manager=collection_manager,
        loader=UnstructuredLoader(),
    )
    main_doc, docs = await pipe.process(
        knowledge_id="zzz",
        collection_name="test",
        owner_id="me",
        path="../tests/assets/pdf/exo7-Cours-de-mathématiques-page40.pdf",
    )

    result = collection_manager.query(
        collection="test", query_vec=collection_manager.get_vector([""])[0], k=2
    )
    assert len(result) == 2
    for doc in docs:
        assert doc.source_id == main_doc.id

    collection_manager.delete_collection(name="test")
    for doc in docs:
        pipe.crud.delete(doc.id)
    pipe.crud.delete(main_doc.id)
