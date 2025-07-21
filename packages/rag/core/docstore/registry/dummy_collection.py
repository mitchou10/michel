from shared.database.schemas.vector.schema import VectorBase
from shared.database.schemas.documents.schema import DocumentCreate
from rag.core.docstore.base_collection import BaseCollectionManager
from typing import Any, Dict, List, Optional, Tuple
import math


class DummyCollectionManager(BaseCollectionManager):
    def __init__(self, client: Any, embedding_model_name: str, size: int = 128) -> None:
        self.size = size
        super().__init__(client, embedding_model_name)

        self._collections: Dict[str, Dict[str, VectorBase]] = {}

    def get_vector(self, documents: List[str]) -> List[List[int]]:
        return [[1] * self.size for _ in documents]

    async def aget_vector(self, documents: List[str]):
        return self.get_vector(documents)

    def _get_vector_size(self) -> int:
        return self.size

    def create_collection(self, name: str, **kwargs: Any) -> None:
        self._collections.setdefault(name, {})

    def delete_collection(self, name: str) -> None:
        self._collections.pop(name, None)

    def list_collections(self) -> List[str]:
        return list(self._collections.keys())

    def collection_exists(self, name: str) -> bool:
        return name in self._collections

    def add_documents(
        self, collection_name: str, documents: List[DocumentCreate]
    ) -> List[DocumentCreate]:
        if not self.collection_exists(collection_name):
            raise ValueError(f"Collection '{collection_name}' does not exist")
        for item in documents:
            assert isinstance(item, DocumentCreate)
            self._collections[collection_name][item.id] = item
        return documents

    def get_document(
        self, collection: str, document_id: str
    ) -> Optional[DocumentCreate]:
        return self._collections.get(collection, {}).get(document_id)

    def update_document(self, collection: str, doc_id: str, new_data: Any) -> None:
        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")
        if doc_id not in self._collections[collection]:
            raise KeyError(
                f"Document ID '{doc_id}' not found in collection '{collection}'"
            )
        # exemple : mise à jour d'un attribut 'data' ou remplace entièrement
        self._collections[collection][
            doc_id
        ] = new_data  # ajuster selon le type attendu

    async def aadd_documents(
        self, collection_name: str, documents: List[DocumentCreate]
    ) -> List[DocumentCreate]:
        return self.add_documents(collection_name=collection_name, documents=documents)

    def delete_documents(self, collection: str, docs_id: List[str]) -> None:
        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' does not exist")
        for doc_id in docs_id:
            self._collections[collection].pop(doc_id, None)

    def query(
        self, collection: str, query_vec: List[float], filter: Any = None, k: int = 5
    ) -> List[Tuple[DocumentCreate, float]]:
        """
        Renvoie les k documents les plus proches selon distance euclidienne à query_vec :
        [(doc, distance), ...] trié par distance croissante.
        """  # noqa E501

        if not self.collection_exists(collection):
            raise ValueError(f"Collection '{collection}' n'existe pas")

        # Récupère tous les documents stockés
        items: list[DocumentCreate] = list(self._collections[collection].values())

        # Calcule la distance euclidienne au carré
        def euclidean_squared(a: List[float], b: List[float]) -> float:
            return sum((x - y) ** 2 for x, y in zip(a, b))

        # Suppose que chaque VectorBase a un attribut `vector` stockant les features
        scored = []
        for item in items:
            vec = item.vector
            if vec is None:
                continue
            dist2 = euclidean_squared(vec, query_vec)
            scored.append((item, math.sqrt(dist2)))

        # Trie par distance croissante et limite à k
        scored.sort(key=lambda tup: tup[1])

        return scored[:k]

    async def aquery(self, collection, query, filter=None, k=5):
        return self.query(collection, query, filter, k)

    async def baquery(self, collection, query_vecs, filter=None, k=5):
        return [await self.aquery(collection, query, filter, k) for query in query_vecs]
