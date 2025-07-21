from typing import List, Optional, Tuple, Any
import asyncio
from qdrant_client import QdrantClient, AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    ScoredPoint,
    SearchParams,
)
from uuid import uuid4

from shared.database.schemas.documents.schema import DocumentCreate
from rag.core.docstore.base_collection import BaseCollectionManager
from openai import OpenAI, AsyncOpenAI


class QdrantCollectionManager(BaseCollectionManager):
    def __init__(
        self,
        client: OpenAI | AsyncOpenAI,
        qdrant_client: QdrantClient | AsyncQdrantClient,
        embedding_model_name: str,
        vector_size: int = 1536,
    ):
        self.vector_size = vector_size
        self.qdrant_client = qdrant_client

        super().__init__(client, embedding_model_name)

    def _get_vector_size(self) -> int:
        return self.vector_size

    def create_collection(self, name: str, **kwargs: Any) -> None:
        if not self.collection_exists(name):
            self.qdrant_client.recreate_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=self.vector_size, distance=Distance.COSINE
                ),
            )

    def delete_collection(self, name: str) -> None:
        self.qdrant_client.delete_collection(collection_name=name)

    def list_collections(self) -> List[str]:
        collections = self.qdrant_client.get_collections()
        return [col.name for col in collections.collections]

    def collection_exists(self, name: str) -> bool:
        try:
            self.qdrant_client.get_collection(collection_name=name)
            return True
        except Exception:
            return False

    def _build_point(self, doc: DocumentCreate) -> PointStruct:
        vector = doc.vector if doc.vector else [0.0] * self.vector_size
        payload = doc.model_dump(exclude={"vector"})
        return PointStruct(id=doc.id or str(uuid4()), vector=vector, payload=payload)

    def add_documents(
        self, collection_name: str, documents: List[DocumentCreate]
    ) -> List[DocumentCreate]:
        self.create_collection(collection_name)

        points = []
        for doc in documents:
            doc_id = doc.id or str(uuid4())
            vector = doc.vector if doc.vector else [0.0] * self.vector_size
            doc.id = doc_id
            points.append(
                PointStruct(
                    id=doc_id, vector=vector, payload=doc.model_dump(exclude={"vector"})
                )
            )

        self.client.upsert(collection_name=collection_name, points=points)
        return documents

    async def aadd_documents(
        self, collection_name: str, documents: List[DocumentCreate]
    ) -> List[DocumentCreate]:
        return self.add_documents(collection_name, documents)

    def delete_documents(self, collection: str, docs_id: List[str]) -> None:
        self.qdrant_client.delete(collection_name=collection, points_selector=docs_id)

    def get_document(
        self, collection: str, document_id: str
    ) -> Optional[DocumentCreate]:
        res = self.client.retrieve(collection_name=collection, ids=[document_id])
        if res:
            payload = res[0].payload
            return DocumentCreate(**payload)
        return None

    def update_document(
        self, collection: str, doc_id: str, new_data: DocumentCreate
    ) -> None:
        self.add_documents(collection, [new_data])

    def query(
        self,
        collection: str,
        query: List[float],
        filter: Optional[Filter] = None,
        k: int = 5,
    ) -> List[Tuple[DocumentCreate, float]]:
        results: List[ScoredPoint] = self.qdrant_client.search(
            collection_name=collection,
            query_vector=query,
            query_filter=filter,
            limit=k,
            search_params=SearchParams(hnsw_ef=128),
        )
        return [(DocumentCreate(**r.payload), r.score) for r in results]

    async def aquery(
        self,
        collection: str,
        query: List[float],
        filter: Optional[Filter] = None,
        k: int = 5,
    ):
        results: List[ScoredPoint] = await self.qdrant_client.search(
            collection_name=collection,
            query_vector=query,
            query_filter=filter,
            limit=k,
            search_params=SearchParams(hnsw_ef=128),
        )

        return [(DocumentCreate(**r.payload), r.score) for r in results]

    async def baquery(
        self,
        collection: str,
        query_vecs: List[List[float]],
        filter: Optional[Filter] = None,
        k: int = 5,
    ):
        results = await asyncio.gather(
            *[
                self.aquery(collection=collection, query_vec=q, filter=filter, k=k)
                for q in query_vecs
            ]
        )
        return results
