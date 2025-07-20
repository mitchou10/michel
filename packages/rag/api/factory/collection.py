import os
from rag.core.docstore.registry.dummy_collection import DummyCollectionManager


if os.environ.get("DEV_MODE", "true") == "true":
    collection_manager = DummyCollectionManager(
        client="", embedding_model_name="", size=12
    )
else:
    from rag.core.docstore.registry.qdrant_collection_manager import (
        QdrantCollectionManager,
    )
    from qdrant_client import QdrantClient
    from openai import AsyncOpenAI

    client_openai = AsyncOpenAI(
        api_key=os.environ["OPENAI_API_KEY"], base_url=os.environ["OPENAI_BASE_URL"]
    )
    model_name = os.environ["OPENAI_EMBEDDING_MODEL_NAME"]

    qdrant_client = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )
    vector_size = client_openai.embeddings.create()
    response = client_openai.embeddings.create(
        input="Voici un texte à vectoriser.",
        model=model_name,
    )
    collection_manager = QdrantCollectionManager(
        client=client_openai,
        qdrant_client=qdrant_client,
        embedding_model_name=model_name,
        vector_size=len(response.data[0].embedding),
    )
