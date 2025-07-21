from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    String,
)

from shared.database.connector.db import Base


class QuestionAnswer(Base):
    __tablename__ = "question_answers"

    id = Column(String, primary_key=True)  # UUID string par exemple
    knowledge_id = Column(String, nullable=True)
    owner_id = Column(String, nullable=False)

    question = Column(String, nullable=False)
    answer = Column(String, nullable=False)

    topics = Column(JSON, nullable=True)  # Thèmes principaux
    tags = Column(JSON, nullable=True)  # Mots-clés additionnels
    extras = Column(JSON, nullable=True)  # Données supplémentaires

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_archived = Column(Boolean, default=False)
    source_id = Column(String, nullable=False)
    vector = Column(JSON, nullable=True)
