from pydantic import BaseModel, Field
from typing import List, Optional, Union


class QAPair(BaseModel):
    question: str = Field(..., description="Question extraite du document")
    answer: str = Field(
        ..., description="Réponse correspondante à la question extraite"
    )


class Summary(BaseModel):
    title: Optional[str] = Field(
        None, description="Extraction du Titre du document ou extrait"
    )
    summary: Optional[str] = Field(
        None, description="Résumé concis du contenu du texte"
    )


class KeywordsTopic(BaseModel):
    main_topics: List[str] = Field(
        default_factory=list,
        description="Liste des sujets principaux traités dans le document",
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Mots-clés extraits pour représenter le contenu",
    )


class QAPairs(BaseModel):
    qa_pairs: List[QAPair] = Field(
        default_factory=list,
        description="Paires questions-réponses extraites du contenu",
    )


class DocumentMetadata(BaseModel):
    sentiment: Optional[str] = Field(
        None, description="Analyse du sentiment général : Positive, Negative, Neutral"
    )
    source: Optional[str] = Field(
        None, description="Source originale du contenu (fichier, URL, etc.)"
    )


class ResponseEnrich(BaseModel):
    text: str = Field(..., description="Original text")
    metadata: Optional[dict[str, Union[QAPairs, Summary, KeywordsTopic]]] = Field(
        default_factory=dict, description="metadatas"
    )


REGISTRY: dict[str, type[BaseModel]] = {
    QAPairs.__name__: QAPairs,
    Summary.__name__: Summary,
    KeywordsTopic.__name__: KeywordsTopic,
}
