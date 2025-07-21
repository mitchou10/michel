from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class VisibilityEnum(str, Enum):
    private = "private"
    public = "public"
    shared = "shared"


class KnowledgeBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str
    owner_id: str
    source_id: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    source_url: Optional[str] = None
    visibility: Optional[VisibilityEnum] = VisibilityEnum.private
    is_archived: Optional[bool] = False
    version: Optional[str] = None


class KnowledgeCreate(KnowledgeBase):
    id: str = Field(default_factory=lambda: str(uuid4()))


class KnowledgeToCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    description: str
    owner_id: str
    source_id: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    source_url: Optional[str] = None
    visibility: Optional[VisibilityEnum] = VisibilityEnum.private
    is_archived: Optional[bool] = False
    version: Optional[str] = None


class KnowledgeUpdate(BaseModel):
    name: Optional[str] = None
    source_id: Optional[str] = None
    description: Optional[str] = None
    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None
    source_url: Optional[str] = None
    visibility: Optional[VisibilityEnum] = None
    is_archived: Optional[bool] = None
    version: Optional[str] = None


class KnowledgeOut(KnowledgeBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime
    updated_at: datetime
