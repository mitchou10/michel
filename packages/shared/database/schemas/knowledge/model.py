import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    String,
    Text,
)

from shared.database.connector.db import Base


class VisibilityEnum(enum.Enum):
    private = "private"
    public = "public"
    shared = "shared"


class Knowledge(Base):
    __tablename__ = "knowledge"

    id = Column(String, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    owner_id = Column(String, nullable=False)
    source_id = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    topics = Column(JSON, nullable=True)  # Thèmes principaux
    tags = Column(JSON, nullable=True)  # Mots-clés additionnels
    extras = Column(JSON, nullable=True)  # Données libres
    source_url = Column(String, nullable=True)  # Lien vers la source
    visibility = Column(
        Enum(VisibilityEnum), default=VisibilityEnum.private
    )  # Visibilité
    is_archived = Column(Boolean, default=False)  # Archiver ou non
    version = Column(String(50), nullable=True)  # Version manuelle
