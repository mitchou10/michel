import pytest
from uuid import uuid4
from qdrant_client import QdrantClient
from shared.database.schemas.documents.schema import DocumentCreate
from rag.core.docstore.registry.qdrant_collection_manager import QdrantCollectionManager


@pytest.fixture
def qdrant_manager() -> QdrantCollectionManager:
    client = QdrantClient(":memory:")  # Qdrant en mémoire
    return QdrantCollectionManager(
        client=client,  # ici on l'utilise comme "client"
        qdrant_client=client,
        embedding_model_name="test-model",
        vector_size=4,
    )


def test_create_and_list_collections(qdrant_manager: QdrantCollectionManager):
    qdrant_manager.create_collection("test_collection")
    collections = qdrant_manager.list_collections()
    assert "test_collection" in collections


def test_add_and_get_document(qdrant_manager: QdrantCollectionManager):
    doc = DocumentCreate(
        id=str(uuid4()),
        owner_id="user123",
        title="doc test",
        content="hello world",
        vector=[0.1, 0.2, 0.3, 0.4],
    )
    qdrant_manager.add_documents("test_collection", [doc])
    retrieved = qdrant_manager.get_document("test_collection", doc.id)
    assert retrieved is not None
    assert retrieved.content == "hello world"
    assert retrieved.owner_id == "user123"


def test_query(qdrant_manager: QdrantCollectionManager):
    doc1 = DocumentCreate(
        id=str(uuid4()),
        owner_id="user123",
        title="A",
        content="A content",
        vector=[1.0, 0.0, 0.0, 0.0],
    )
    doc2 = DocumentCreate(
        id=str(uuid4()),
        owner_id="user456",
        title="B",
        content="B content",
        vector=[0.0, 1.0, 0.0, 0.0],
    )

    qdrant_manager.add_documents("test_collection", [doc1, doc2])

    results = qdrant_manager.query(
        collection="test_collection",
        query_vec=[1.0, 0.0, 0.0, 0.0],
        k=1,
    )

    assert len(results) == 1
    assert results[0][0].title == "A"


def test_delete_document(qdrant_manager: QdrantCollectionManager):
    doc = DocumentCreate(
        id=str(uuid4()),
        owner_id="user789",
        title="ToDelete",
        content="bye",
        vector=[0.1, 0.1, 0.1, 0.1],
    )
    qdrant_manager.add_documents("test_collection", [doc])
    qdrant_manager.delete_documents("test_collection", [doc.id])
    assert qdrant_manager.get_document("test_collection", doc.id) is None


def test_update_document(qdrant_manager):
    doc = DocumentCreate(
        id=str(uuid4()),
        owner_id="user999",
        title="Original",
        content="original content",
        vector=[0.5, 0.5, 0.5, 0.5],
    )
    qdrant_manager.add_documents("test_collection", [doc])

    doc.content = "updated content"
    qdrant_manager.update_document("test_collection", doc.id, doc)

    updated = qdrant_manager.get_document("test_collection", doc.id)
    assert updated.content == "updated content"
