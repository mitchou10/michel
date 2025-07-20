# tests/test_dummy_collection_manager.py

import math
import pytest
from shared.database.schemas.documents.schema import DocumentCreate
from rag.core.docstore.registry.dummy_collection import DummyCollectionManager


@pytest.fixture
def manager() -> DummyCollectionManager:
    # client et embedding_model_name peuvent être des mocks ou None
    return DummyCollectionManager(
        client=None, embedding_model_name="test_model", size=4
    )


def test_create_and_list_collections(manager: DummyCollectionManager):
    assert manager.list_collections() == []
    manager.create_collection("col1")
    assert "col1" in manager.list_collections()
    assert manager.collection_exists("col1")


def test_add_and_get_document(manager: DummyCollectionManager):
    manager.create_collection("col1")
    vec = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[0.1, 0.2, 0.3, 0.4]
    )
    res = manager.add_documents("col1", [vec])
    assert res == [vec], "add_documents should return the same list"
    assert manager.get_document("col1", vec.id) is vec


def test_get_vector(manager: DummyCollectionManager):
    # get vector
    v = manager.get_vector(documents=["vect"])
    assert v == [[1, 1, 1, 1]]


def test_add_documents_to_nonexistent_collection(manager: DummyCollectionManager):
    vec = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[0.1, 0.2, 0.3, 0.4]
    )
    with pytest.raises(ValueError):
        manager.add_documents("nope", [vec])


def test_delete_collections_and_documents(manager: DummyCollectionManager):
    manager.create_collection("col1")
    vec = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[0.1, 0.2, 0.3, 0.4]
    )
    manager.add_documents("col1", [vec])
    manager.delete_documents("col1", [vec.id])
    assert manager.get_document("col1", vec.id) is None
    manager.delete_collection("col1")
    assert not manager.collection_exists("col1")


def test_update_document(manager: DummyCollectionManager):
    manager.create_collection("col1")
    vec = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[1, 1, 1, 1]
    )
    manager.add_documents("col1", [vec])
    new_vec = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[2, 2, 2, 2]
    )
    new_vec.id = vec.id
    manager.update_document("col1", vec.id, new_vec)
    assert manager.get_document("col1", vec.id) is new_vec

    with pytest.raises(KeyError):
        manager.update_document("col1", "unknown", new_vec)
    with pytest.raises(ValueError):
        manager.update_document("nope", "doc1", new_vec)


def test_delete_document(manager: DummyCollectionManager):
    with pytest.raises(ValueError):
        manager.delete_documents("dddd", docs_id=["1"])


def test_query(manager: DummyCollectionManager):
    manager.create_collection("col1")
    v1 = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[0, 0, 0, 0]
    )
    v2 = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[3, 4, 0, 0]
    )
    v3 = DocumentCreate(
        knowledge_id="col1", title="", owner_id="1", vector=[4, 3, 0, 0]
    )

    manager.add_documents("col1", [v1, v2, v3])

    # requête au centre
    q = [0, 0, 0, 0]
    results = manager.query("col1", q, k=2)
    assert len(results) == 2
    ids = [item.id for item, dist in results]
    assert v1.id in ids and ((v2.id in ids) or (v2.id in ids))

    # vérifier distances calculées
    dist_map = {item.id: dist for item, dist in results}
    assert math.isclose(dist_map[v1.id], 0.0)
    assert (
        sorted([math.isclose(d, 5.0, rel_tol=1e-6) for d in dist_map.values()]).count(
            True
        )
        >= 1
    )


def test_query_empty_or_missing(manager: DummyCollectionManager):
    manager.create_collection("col1")
    result = manager.query("col1", [1, 2, 3, 4], k=5)
    assert result == []

    with pytest.raises(ValueError):
        manager.query("nope", [1, 2, 3, 4])
