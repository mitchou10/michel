from collections import defaultdict

from unstructured.partition.auto import partition

from services.database.schemas.documents.schema import DocumentCreate
from services.rag.core.document.loader.base import BaseLoader


class UnstructuredLoader(BaseLoader):
    def load(self, path: str, owner_id: str) -> list[DocumentCreate]:
        elements = partition(filename=path)
        pages: list[DocumentCreate] = []
        main_doument = DocumentCreate(
            owner_id=owner_id, title="", file_url=path, topics=[], tags=[], extras={}
        )
        pages_content = defaultdict(str)

        for el in elements:
            page_number = getattr(el.metadata, "page_number", 1)
            if hasattr(el, "to_markdown"):
                pages_content[page_number] += el.to_markdown() + "\n"
            else:
                pages_content[page_number] += str(el) + "\n"

        for page_number in pages_content:
            doc = DocumentCreate(
                owner_id=main_doument.owner_id,
                title=main_doument.title,
                file_url=path,
                source_id=main_doument.id,
                content=pages_content[page_number],
                next_doc_id=None,
                topics=[],
                tags=[],
                extras={"page_number": page_number},
            )
            pages.append(doc)
        next_doc_id = None
        for doc in reversed(pages):
            doc.next_doc_id = next_doc_id
            next_doc_id = doc.id

        main_doument.extras.update(
            {"total_pages": len(pages_content)},
        )
        pages.append(main_doument)

        return pages
