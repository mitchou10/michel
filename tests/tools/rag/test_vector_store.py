import asyncio
import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import VectorStore
from services.tools.rag.vector_store import (
    BaseVectorStore,
    FileToDocumentConverter,
)


class DummyVectorStore:
    def __init__(self):
        self.docs: list[Document] = [
            Document(
                page_content="Ceci est un document de test.",
                metadata={"source": "test.txt", "file_id": "kkk"},
                id="1",
            )
        ]
        self.deleted_ids = []

    async def aadd_documents(self, docs):
        self.docs.extend(docs)

    async def asimilarity_search(self, query, k=5, filter=None):
        # Retourne tous les documents pour le test
        return self.docs[:k]

    def search(self, query: str = "", filter: dict = dict()):
        # Retourne tous les documents qui ont le bon file_id
        return [
            doc
            for doc in self.docs
            if doc.metadata.get("file_id") == filter.get("file_id")
        ]

    async def adelete(self, ids: list[str]):
        for i in range(len(self.docs)):
            if self.docs[i].id in ids:
                print(
                    f"Deleting document with file_id: {self.docs[i].metadata.get('file_id')}"
                )
                self.deleted_ids.append(self.docs[i].metadata.get("file_id"))
                self.docs.pop(i)


class DummyEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [[0.0] * 10 for _ in texts]

    def embed_query(self, text):
        return [0.0] * 10


@pytest.fixture
def file_to_document_converter() -> FileToDocumentConverter:
    def converter(file_path, file_id):
        # Convertit le contenu du fichier en Document
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return [
            Document(
                page_content=content,
                metadata={"source": str(file_path), "file_id": file_id},
                id=file_id,
            )
        ]

    return converter


@pytest.fixture
def dummy_vector_store() -> DummyVectorStore:
    """
    Fixture to provide a dummy vector store for testing.
    """
    return DummyVectorStore()


@pytest.fixture
def base_vector_store(
    dummy_vector_store: DummyVectorStore, file_to_document_converter
) -> BaseVectorStore:
    return BaseVectorStore(
        vector_store=dummy_vector_store,
        file_to_document_converter=file_to_document_converter,
    )


def test_add_file(tmp_path, base_vector_store: BaseVectorStore):
    # Crée un fichier temporaire
    file_path = tmp_path / "test.txt"
    file_path.write_text("Ceci est un test.")
    file_id = "file123"
    # Teste l'ajout
    import asyncio

    asyncio.run(base_vector_store.add_file(file_path, file_id))
    # Vérifie que le document a bien été ajouté

    assert any(
        doc.metadata.get("file_id") == file_id
        for doc in base_vector_store.vector_store.docs
    )


def test_query(tmp_path, base_vector_store: BaseVectorStore):
    # Ajoute un document
    file_path = tmp_path / "test.txt"
    file_path.write_text("Ceci est un test.")
    file_id = "file123"
    import asyncio

    asyncio.run(base_vector_store.add_file(file_path, file_id))
    # Teste la recherche
    results = asyncio.run(base_vector_store.query("test"))
    assert isinstance(results, list)
    assert any(isinstance(doc, Document) for doc in results)


def test_delete_file(tmp_path, base_vector_store: BaseVectorStore):
    # Ajoute un document
    file_path = tmp_path / "test.txt"
    file_path.write_text("Ceci est un test.")
    file_id = "file123"
    import asyncio

    asyncio.run(base_vector_store.add_file(file_path, file_id))
    # Teste la suppression
    asyncio.run(base_vector_store.delete_file(file_id))

    # Vérifie que l'id a bien été marqué pour suppression
    assert file_id in base_vector_store.vector_store.deleted_ids
