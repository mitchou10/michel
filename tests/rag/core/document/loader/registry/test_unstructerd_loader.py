from rag.core.document.loader.registry.unstructured_loader import UnstructuredLoader


def test_unstructerd_loader():
    loader = UnstructuredLoader()
    pages = loader.load(
        path="../tests/assets/pdf/exo7-Cours-de-mathématiques-page40.pdf",
        owner_id="test-owner",
    )
    sources_id = []
    next_doc_id = None
    for page in pages[:-1]:
        print(
            f"Page {page.extras.get('page_number', 'N/A')} - source_id: {page.source_id} - next_doc_id: {page.next_doc_id}"
        )
        sources_id.append(page.source_id)
        assert next_doc_id == page.next_doc_id
        next_doc_id = page.next_doc_id

    assert len(set(sources_id)) == 1
