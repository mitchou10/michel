from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class QuestionAnswerBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_id: Optional[str] = None
    owner_id: str

    question: str
    answer: str

    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None

    is_archived: Optional[bool] = False
    source_id: str
    vector: Optional[list] = Field(default_factory=list)


class QuestionAnswerCreate(QuestionAnswerBase):
    id: str = Field(default_factory=lambda: str(uuid4()))


class QuestionAnswerToCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    owner_id: str

    question: str
    answer: str

    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None

    is_archived: Optional[bool] = False
    source_id: str = None
    vector: Optional[list] = Field(default_factory=list)


class QuestionAnswerUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    knowledge_id: Optional[str] = None
    owner_id: Optional[str] = None

    question: Optional[str] = None
    answer: Optional[str] = None

    topics: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    extras: Optional[Dict] = None

    is_archived: Optional[bool] = False
    source_id: Optional[str] = None
    vector: Optional[list] = Field(default_factory=list)


class QuestionAnswerInDBBase(QuestionAnswerBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime
    updated_at: datetime


class QuestionAnswer(QuestionAnswerInDBBase):
    pass  # schéma retourné par l’API, complet avec id + timestamps


class QuestionAnswerInDB(QuestionAnswerInDBBase):
    pass  # utilisé en interne, même que Document ici
