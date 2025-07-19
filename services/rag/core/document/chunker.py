import nltk
from nltk.tokenize import sent_tokenize, word_tokenize

nltk.download("punkt")


def chunk_by_words(text: str, chunk_size: int = 100, overlap: int = 0) -> list[str]:
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap  # pour un éventuel recouvrement

    return chunks


def chunk_hybrid_by_sentence_and_word(
    text: str, max_words: int = 300, overlap_sentences: int = 0
) -> list[str]:
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = []
    current_word_count = 0

    for sentence in sentences:
        words_in_sentence = word_tokenize(sentence)
        word_count = len(words_in_sentence)

        # If adding this sentence exceeds max_words, flush current chunk
        if current_word_count + word_count > max_words:
            if current_chunk:
                chunks.append(" ".join(current_chunk))

            # Handle sentence-level overlap
            if overlap_sentences > 0:
                overlap = (
                    current_chunk[-overlap_sentences:]
                    if len(current_chunk) >= overlap_sentences
                    else current_chunk
                )
                current_chunk = overlap[:]
                current_word_count = sum(len(word_tokenize(s)) for s in current_chunk)
            else:
                current_chunk = []
                current_word_count = 0

        current_chunk.append(sentence)
        current_word_count += word_count

    # Flush the final chunk
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks
