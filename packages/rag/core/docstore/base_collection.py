import asyncio
from abc import ABC, abstractmethod
from typing import Union, Optional
from shared.database.schemas.vector.schema import VectorBase

from openai import AsyncOpenAI, OpenAI


class BaseCollectionManager(ABC):
    def __init__(self, client: Union[AsyncOpenAI, OpenAI], embedding_model_name: str):
        self.client = client
        self.embedding_model_name = embedding_model_name
        self.vector_size = self._get_vector_size()

    def get_vector(self, documents: list[str]) -> list:
        if isinstance(self.client, AsyncOpenAI):
            # Do not call asyncio.run inside an async loop (safe pattern)
            return asyncio.run(self.aget_vector(documents))
        else:
            response = self.client.embeddings.create(
                model=self.embedding_model_name, input=documents
            )
            return [data.embedding for data in response.data]

    async def aget_vector(self, documents: list[str]) -> list:
        response = await self.client.embeddings.create(
            model=self.embedding_model_name, input=documents
        )
        return [data.embedding for data in response.data]

    def _get_vector_size(self) -> int:
        sample_text = ["Ceci est un texte."]
        embs = self.get_vector(documents=sample_text)
        return len(embs[0])

    @abstractmethod
    def create_collection(self, name: str, **kwargs): ...

    @abstractmethod
    def delete_collection(self, name: str): ...

    @abstractmethod
    def list_collections(self) -> list: ...

    @abstractmethod
    def collection_exists(self, name: str) -> bool: ...
    @abstractmethod
    def add_documents(self, collection_name: str, documents: list): ...

    @abstractmethod
    async def aadd_documents(self, collection_name: str, documents: list): ...

    @abstractmethod
    def get_document(self, collection: str, document_id: str) -> VectorBase: ...

    @abstractmethod
    def update_document(
        self, collection: str, doc_id: str, new_data: VectorBase
    ) -> VectorBase: ...

    @abstractmethod
    def delete_documents(self, collection: str, docs_id: list[str]) -> bool: ...

    @abstractmethod
    def query(
        self, collection: str, query: str, filter: dict = None, k: int = 5
    ) -> list[VectorBase]: ...

    @abstractmethod
    def aquery(
        self, collection: str, query: str, filter: dict = None, k: int = 5
    ) -> list[VectorBase]: ...

    @abstractmethod
    async def baquery(
        self,
        collection: str,
        query_vecs: list[list[float]],
        filter: Optional[any] = None,
        k: int = 5,
    ): ...
