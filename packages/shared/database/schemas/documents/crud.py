from shared.database.schemas.base import BaseCrud
from shared.database.schemas.documents.model import Document
from shared.database.schemas.documents.schema import (
    DocumentBase,
    DocumentCreate,
    DocumentUpdate,
)


class DocumentCrud(BaseCrud[Document, DocumentCreate, DocumentUpdate, DocumentBase]):
    def __init__(self, model=Document, model_base=DocumentBase):
        super().__init__(model, model_base)


document_crud = DocumentCrud()
