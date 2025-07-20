from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from shared.database.schemas.vector.schema import VectorBase


class DocumentBase(BaseModel):
    id: str
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    owner_id: str
    title: str
    content: Optional[str] = None
    file_url: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    is_archived: Optional[bool] = False
    source_id: Optional[str] = None
    next_doc_id: Optional[str] = None
    vector: Optional[VectorBase] = None


class DocumentCreate(DocumentBase):
    id: str = Field(default_factory=lambda: str(uuid4()))


class DocumentToCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    owner_id: str
    title: str
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    is_archived: Optional[bool] = False
    source_id: Optional[str] = None
    next_doc_id: Optional[str] = None


class DocumentUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    owner_id: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    file_url: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    is_archived: Optional[bool] = False
    source_id: Optional[str] = None
    next_doc_id: Optional[str] = None
    vector: Optional[VectorBase] = None


class DocumentInDBBase(DocumentBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime
    updated_at: datetime


class Document(DocumentInDBBase):
    pass  # schéma retourné par l’API, complet avec id + timestamps


class DocumentInDB(DocumentInDBBase):
    pass  # utilisé en interne, même que Document ici
