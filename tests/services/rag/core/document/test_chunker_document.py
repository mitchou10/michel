from services.rag.core.document.chunker import (
    chunk_by_words,
    chunk_hybrid_by_sentence_and_word,
)


def test_chunk_by_words():
    sample = (
        "Ceci est un document de test pour découper le contenu en plusieurs morceaux."
    )

    assert chunk_by_words(sample, chunk_size=5) == [
        "Ceci est un document de",
        "test pour découper le contenu",
        "en plusieurs morceaux.",
    ]


def test_chunk_hybrid_by_sentence_and_word_no_overlap():
    sample_text = (
        "L’intelligence artificielle transforme le monde. "
        "Elle modifie la manière dont nous travaillons. "
        "Les entreprises l’utilisent pour automatiser des tâches répétitives. "
        "Cela améliore la productivité. "
        "Cependant, cela soulève aussi des questions éthiques importantes. "
        "Le débat continue."
    )
    chunks = chunk_hybrid_by_sentence_and_word(
        sample_text, max_words=10, overlap_sentences=0
    )
    assert isinstance(chunks, list)
    assert len(chunks) >= 1
    for chunk in chunks:
        assert isinstance(chunk, str)
        word_count = len(chunk.split())
        assert word_count <= 25


def test_chunk_hybrid_by_sentence_and_word_with_overlap():
    sample_text = (
        "L’intelligence artificielle transforme le monde. "
        "Elle modifie la manière dont nous travaillons. "
        "Les entreprises l’utilisent pour automatiser des tâches répétitives. "
        "Cela améliore la productivité. "
        "Cependant, cela soulève aussi des questions éthiques importantes. "
        "Le débat continue."
    )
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
