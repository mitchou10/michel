from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    String,
    Text,
)

from services.database.connector.db import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True)  # UUID string par exemple
    knowledge_id = Column(String, nullable=True)
    owner_id = Column(String, nullable=False)

    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)  # contenu du document (texte, résumé, etc.)
    file_url = Column(
        String, nullable=True
    )  # lien vers le fichier stocké (ex: S3, local)

    topics = Column(JSON, nullable=True)  # Thèmes principaux
    tags = Column(JSON, nullable=True)  # Mots-clés additionnels
    extras = Column(JSON, nullable=True)  # Données supplémentaires

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_archived = Column(Boolean, default=False)
    source_id = Column(String, nullable=True)
    next_doc_id = Column(String, nullable=True)
    vector = Column(JSON, nullable=True)  # Données supplémentaires
