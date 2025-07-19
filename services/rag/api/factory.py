from services.database.connector.file import BaseFileConnector, LocalFileConnector
from services.database.schemas.documents.crud import DocumentCrud
from services.database.schemas.knowledge.crud import KnowledgeCrud
from services.rag.core.docstore.collection_base import BaseCollectionManager
from services.rag.core.docstore.dummy_collection import DummyCollectionManager

collection_manager: BaseCollectionManager = DummyCollectionManager(
    client=None, embedding_model_name="dummy"
)
document_crud = DocumentCrud()
knowledge_crud = KnowledgeCrud()
file_connector: BaseFileConnector = LocalFileConnector("/tmp/rag")
