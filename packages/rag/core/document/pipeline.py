from rag.core.document.loader.base import BaseLoader
from rag.core.docstore.base_collection import BaseCollectionManager
from rag.core.document.chunking.chunker import chunk_hybrid_by_sentence_and_word
from shared.database.schemas.documents.crud import DocumentCrud
from shared.database.schemas.documents.schema import DocumentCreate


class PipelineDocument:
    def __init__(
        self,
        crud: DocumentCrud,
        collection_manager: BaseCollectionManager,
        loader: BaseLoader,
    ):
        self.loader = loader
        self.crud = crud
        self.collection_manager = collection_manager

    async def process(
        self,
        knowledge_id: str,
        collection_name: str,
        owner_id: str,
        path: str,
        max_words: int = 300,
        overlap: int = 0,
    ) -> tuple[DocumentCreate, list[DocumentCreate]]:
        documents: list[DocumentCreate] = self.loader.load(path=path, owner_id=owner_id)
        doc_to_send: list[DocumentCreate] = []
        main_doc = None
        for doc in documents:
            if doc.content:
                chunks = chunk_hybrid_by_sentence_and_word(
                    text=doc.content, max_words=max_words, overlap_sentences=overlap
                )
                vectors = await self.collection_manager.aget_vector(documents=chunks)
                for chunk, vector in zip(chunks, vectors):
                    vector = DocumentCreate(
                        knowledge_id=knowledge_id,
                        owner_id=owner_id,
                        title=doc.title,
                        content=chunk,
                        topics=doc.topics,
                        tags=doc.tags,
                        extras={},
                        source_id=doc.source_id,
                        next_doc_id=doc.next_doc_id,
                        vector=vector,
                    )

                    doc_to_send.append(vector)
            else:
                doc.knowledge_id = knowledge_id
                doc.owner_id = owner_id
                main_doc = self.crud.create(obj_in=DocumentCreate(**doc.model_dump()))

        await self.collection_manager.aadd_documents(
            collection_name=collection_name, documents=doc_to_send
        )
        docs = []
        for doc in doc_to_send:
            tmp_doc = DocumentCreate(**doc.model_dump())
            self.crud.create(obj_in=tmp_doc)
            docs.append(tmp_doc)

        return main_doc, docs
