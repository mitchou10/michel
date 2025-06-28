from pathlib import Path
from typing import Optional, Protocol, runtime_checkable
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import VectorStore
from langchain_core.documents import Document


@runtime_checkable
class VectorStoreFactoryProtocol(Protocol):
    def __call__(
        self, embedding: Embeddings, collection: Optional[str] = None
    ) -> VectorStore: ...


@runtime_checkable
class FileToDocumentConverter(Protocol):
    def __call__(self, file_path: Path, file_id: str) -> list[Document]:
        """
        Convertit un fichier en Document.
        """
        ...


class BaseVectorStore:
    """
    Abstract base class for vector stores.
    """

    def __init__(
        self,
        embedding: Embeddings,
        vector_store_factory: VectorStoreFactoryProtocol,
        file_to_document_converter: FileToDocumentConverter,
    ):
        """
        vector_store_factory doit être une fonction qui prend un nom de collection et retourne un VectorStore.
        """
        if not callable(vector_store_factory):
            raise ValueError(
                "vector_store_factory must be a callable that returns a VectorStore."
            )
        if not isinstance(vector_store_factory, VectorStoreFactoryProtocol):
            raise TypeError(
                "vector_store_factory must implement VectorStoreFactoryProtocol."
            )
        if not hasattr(vector_store_factory, "__call__"):
            raise TypeError("vector_store_factory must be callable.")

        if not isinstance(embedding, Embeddings):
            raise TypeError("embedding must be an instance of Embeddings.")
        if not callable(file_to_document_converter):
            raise TypeError("file_to_document_converter must be callable.")

        self.vector_store_factory = vector_store_factory
        self.embedding = embedding
        self.file_to_document_converter = file_to_document_converter

    def get_vector_store(self, collection: str = None) -> VectorStore:
        """
        Retourne le vector store pour la collection demandée.
        """
        if collection is None:
            return self.vector_store_factory(
                embedding=self.embedding
            )  # collection par défaut
        return self.vector_store_factory(
            embedding=self.embedding, collection=collection
        )

    async def add_file(self, file_path: Path, file_id: str, collection: str = None):
        """
        Add documents to the vector store.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File {file_path} does not exist.")

        # Load the file content and create a Document
        documents = self.file_to_document_converter(file_path, file_id)
        vector_store = self.get_vector_store(collection)

        # Add the document to the vector store
        await vector_store.aadd_documents(documents)

    async def query(
        self, query: str, top_k: int = 5, filter: dict = None, collection: str = None
    ) -> list[Document]:
        """
        Query the vector store.
        """
        vector_store = self.get_vector_store(collection)
        return await vector_store.asimilarity_search(query, k=top_k, filter=filter)

    async def delete_file(self, file_id: str, collection: str = None):
        """
        Delete a file from the vector store.
        """
        vector_store = self.get_vector_store(collection)
        documents = vector_store.search(query="", filter={"file_id": file_id})
        if not documents:
            return

        await vector_store.adelete(ids=[doc.id for doc in documents])
        # await self.delete_file(file_id, collection)
