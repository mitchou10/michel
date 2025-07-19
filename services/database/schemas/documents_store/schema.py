from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class VectorBase(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    content: str
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    is_archived: Optional[bool] = False
    vector: list[float] = Field(default_factory=list)
    source_id: Optional[str] = None
    next_doc_id: Optional[str] = None
