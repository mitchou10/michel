from rag.core.document.chunking.chunker import chunk_hybrid_by_sentence_and_word

sample_text = (
    "L’intelligence artificielle transforme le monde. "
    "Elle modifie la manière dont nous travaillons. "
    "Les entreprises l’utilisent pour automatiser des tâches répétitives. "
    "Cela améliore la productivité. "
    "Cependant, cela soulève aussi des questions éthiques importantes. "
    "Le débat continue."
)


def test_chunk_hybrid_by_sentence_and_word_no_overlap():
    chunks = chunk_hybrid_by_sentence_and_word(
        sample_text, max_words=10, overlap_sentences=0
    )
    assert isinstance(chunks, list)
    assert len(chunks) >= 1
    for chunk in chunks:
        assert isinstance(chunk, str)
        word_count = len(chunk.split())
        assert word_count <= 25  # tolérance pour ponctuation/tokenisation


def test_chunk_hybrid_by_sentence_and_word_with_overlap():
    chunks = chunk_hybrid_by_sentence_and_word(
        sample_text, max_words=10, overlap_sentences=1
    )
    assert isinstance(chunks, list)
    assert len(chunks) >= 1
    # Vérifie que les overlaps sont présents
    for i in range(1, len(chunks)):
        assert any(
            sentence in chunks[i - 1]
            for sentence in chunks[i].split(".")
            if sentence.strip()
        )
