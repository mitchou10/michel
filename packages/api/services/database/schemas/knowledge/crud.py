# crud/knowledge_crud.py

from services.database.schemas.base import BaseCrud
from services.database.schemas.knowledge.model import Knowledge
from services.database.schemas.knowledge.schema import (
    KnowledgeBase,
    KnowledgeCreate,
    KnowledgeUpdate,
)


class KnowledgeCrud(
    BaseCrud[Knowledge, KnowledgeCreate, KnowledgeUpdate, KnowledgeBase]
):
    def __init__(self, model=Knowledge, model_base=KnowledgeBase):
        super().__init__(model, model_base)


knowledge_crud = KnowledgeCrud()
