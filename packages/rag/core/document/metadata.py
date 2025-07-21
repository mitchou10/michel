from openai import OpenAI, AsyncOpenAI
import instructor
import asyncio


from pydantic import BaseModel
from typing import List, Type, Dict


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
