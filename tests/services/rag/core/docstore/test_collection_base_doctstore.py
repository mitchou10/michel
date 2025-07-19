from unittest.mock import MagicMock

import pytest

from services.rag.core.docstore.collection_base import BaseCollectionManager


class DummyCollectionManager(BaseCollectionManager):
    def create_collection(self, name: str, **kwargs): ...
    def delete_collection(self, name: str): ...
    def list_collections(self) -> list: ...
    def collection_exists(self, name: str) -> bool: ...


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
