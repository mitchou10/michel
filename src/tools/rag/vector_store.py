from pathlib import Path
from typing import Optional, Protocol, runtime_checkable
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import VectorStore
from langchain_core.documents import Document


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
        vector_store: VectorStore,
        file_to_document_converter: FileToDocumentConverter,
    ):
        """
        vector_store doit être une instance de VectorStore.
        """
        self.vector_store = vector_store
        self.file_to_document_converter = file_to_document_converter

    async def add_file(self, file_path: Path, file_id: str):
        """
        Add documents to the vector store.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File {file_path} does not exist.")

        # Load the file content and create a Document
        documents = self.file_to_document_converter(file_path, file_id)

        # Add the document to the vector store
        await self.vector_store.aadd_documents(documents)

    async def query(
        self, query: str, top_k: int = 5, filter: dict = None
    ) -> list[Document]:
        """
        Query the vector store.
        """
        return await self.vector_store.asimilarity_search(query, k=top_k, filter=filter)

    async def delete_file(self, file_id: str):
        """
        Delete a file from the vector store.
        """
        documents = self.vector_store.search(query="", filter={"file_id": file_id})
        if not documents:
            return

        await self.vector_store.adelete(ids=[doc.id for doc in documents])
        # await self.delete_file(file_id, collection)
