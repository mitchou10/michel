from unittest.mock import MagicMock

import pytest

from rag.core.docstore.base_collection import BaseCollectionManager


class DummyCollectionManager(BaseCollectionManager):
    def create_collection(self, name: str, **kwargs): ...
    def delete_collection(self, name: str): ...
    def list_collections(self) -> list: ...
    def collection_exists(self, name: str) -> bool: ...
    async def aadd_documents(self, collection_name, documents): ...
    def add_documents(self, collection_name, documents): ...
    def delete_documents(self, collection, docs_id): ...
    def get_document(self, collection, document_id): ...
    def update_document(self, collection, doc_id, new_data): ...
    def query(self, collection, query, filter=None, k=5): ...
    async def aquery(self, collection, query, filter=None, k=5): ...
    async def baquery(self, collection, query_vecs, filter=None, k=5): ...


@pytest.fixture
def mock_openai_client():
    mock = MagicMock()
    mock.embeddings.create.return_value = MagicMock(
        data=[MagicMock(embedding=[0.0] * 1536)]
    )
    return mock


def test_vector_size(mock_openai_client):
    manager = DummyCollectionManager(
        client=mock_openai_client, embedding_model_name="text-embedding-3-small"
    )
    assert manager.vector_size == 1536


def test_get_vector(mock_openai_client):
    manager = DummyCollectionManager(
        client=mock_openai_client, embedding_model_name="text-embedding-3-small"
    )
    vectors = manager.get_vector(["Texte test"])
    assert isinstance(vectors, list)
    assert len(vectors[0]) == 1536
