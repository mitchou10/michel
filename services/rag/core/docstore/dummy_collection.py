from services.database.schemas.documents_store.schema import VectorBase
from services.rag.core.docstore.collection_base import BaseCollectionManager


class DummyCollectionManager(BaseCollectionManager):
    def __init__(self, client, embedding_model_name, size: int = 128):
        self.size = size
        self.__collections = {}
        super().__init__(client, embedding_model_name)

    def get_vector(self, documents: list[str]) -> list:
        return [[1] * self.size for _ in documents]

    def _get_vector_size(self) -> int:
        return self.size

    def create_collection(self, name: str, **kwargs):
        if name not in self.__collections:
            self.__collections[name] = {}

    def delete_collection(self, name: str):
        if name in self.__collections:
            del self.__collections[name]

    def list_collections(self) -> list:
        return list(self.__collections.keys())

    def collection_exists(self, name: str) -> bool:
        return name in self.__collections

    def add_documents(self, collection_name: str, documents: list[VectorBase]):
        if not self.collection_exists(collection_name):
            raise
        for item in documents:
            self.__collections[collection_name][item.id] = item

        return documents

    def get_document(self, collection, document_id):
        return self.__collections.get(collection, {}).get(document_id)

    def update_document(self, collection, doc_id, new_data): ...

    async def aadd_documents(self, collection_name, documents):
        return self.add_documents(collection_name=collection_name, documents=documents)

    def delete_documents(self, collection, docs_id):
        for doc_id in docs_id:
            if doc_id in self.__collections[collection]:
                del self.__collections[collection][doc_id]

    def query(self, collection, query, filter=None, k=5): ...
