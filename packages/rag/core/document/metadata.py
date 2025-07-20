from openai import OpenAI, AsyncOpenAI
import instructor
import asyncio


from pydantic import BaseModel, Field
from typing import List, Optional, Type, Dict, Union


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


class EnrichDocument:
    def __init__(
        self,
        model_name: str,
        client: OpenAI | AsyncOpenAI,
    ):
        self.client = instructor.from_openai(client=client)

        self.model_name = model_name

    async def _process_single(
        self,
        text: str,
        base_model: Type[BaseModel],
    ) -> BaseModel:
        response = await self.client.chat.completions.create(
            model=self.model_name,
            response_model=base_model,
            messages=[
                {
                    "role": "system",
                    "content": "Extract data from this document in the same language using provided format.",  # noqa
                },
                {"role": "user", "content": text},
            ],
        )
        return response

    async def process(
        self,
        texts: List[str],
        metadata_schema: List[Type[BaseModel]],
    ) -> List[Dict[str, BaseModel]]:
        results = []

        async def process_text(text: str) -> Dict[str, BaseModel]:
            # Pour chaque modèle, on lance une tâche async en parallèle
            tasks = [
                self._process_single(text, base_model) for base_model in metadata_schema
            ]
            meta_results = await asyncio.gather(*tasks)
            # On mappe les résultats à leur modèle (nom de classe)
            return {
                "text": text,
                "metadata": {
                    base_model.__name__: meta_result
                    for base_model, meta_result in zip(metadata_schema, meta_results)
                },
            }

        # Lance en parallèle le traitement de tous les textes
        results = await asyncio.gather(*(process_text(t) for t in texts))
        return results
