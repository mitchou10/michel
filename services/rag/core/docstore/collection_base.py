import asyncio
from abc import ABC, abstractmethod
from typing import Union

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
