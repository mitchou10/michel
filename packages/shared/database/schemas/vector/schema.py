from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class VectorBase(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: str
    owner_id: str
    title: Optional[str] = None
    content: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    is_archived: Optional[bool] = False
    source_id: Optional[str] = None
    next_doc_id: Optional[str] = None
    embdding: Optional[list] = Field(default_factory=list)
