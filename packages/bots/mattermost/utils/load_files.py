import os
from uuid import uuid4

import markitdown
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.vectorstores.qdrant import Qdrant
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_openai.embeddings import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

md = markitdown.MarkItDown(enable_builtins=True, enable_extensions=True)
text_splitter = CharacterTextSplitter()
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_API_BASE = os.environ["OPENAI_API_BASE"]
MATTERMOST_TOKEN = os.environ["MATTERMOST_TOKEN"]
MATTERMOST_URL = os.environ["MATTERMOST_URL"]
OPENAI_MODEL = os.environ["OPENAI_MODEL"]
OPENAI_EMBEDDING_MODEL = os.environ["OPENAI_EMBEDDING_MODEL"]
QDRANT_LOCAL_PATH = os.environ.get("QDRANT_LOCAL_PATH")
QDRANT_URL = os.environ.get("QDRANT_URL")
QDRANT_API_KEY = os.environ.get("QDRANT_API_KEY")
client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY, path=QDRANT_LOCAL_PATH)

embedding = OpenAIEmbeddings(
    api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_EMBEDDING_MODEL
)


def converter_file_to_document(file_path: str, metadata: dict) -> list[Document]:
    # Convertit le contenu du fichier en Document
    if "file_path" not in metadata:
        metadata["file_path"] = file_path

    md.convert_local(file_path).markdown
    texts = text_splitter.split_text(md.convert_local(file_path).markdown)

    return [
        Document(
            page_content=text,
            metadata=metadata,
            id=uuid4().hex,
        )
        for text in texts
    ]


def get_gdrant_collection(
    collection: str, embeddings: Embeddings = embedding, client: QdrantClient = client
) -> Qdrant:
    """
    Retourne le nom de la collection Qdrant.
    Si la collection n'existe pas, elle est créée.
    """
    if not client.collection_exists(collection):
        client.recreate_collection(
            collection_name=collection,
            vectors_config=VectorParams(
                size=len(embedding.embed_query("test")), distance=Distance.COSINE
            ),
        )
    vector_store = QdrantVectorStore(
        client=client,
        collection_name=collection,
        embedding=embeddings,
    )

    return vector_store
