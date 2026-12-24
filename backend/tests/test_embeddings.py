from app.rag.chunking import chunk_text


def test_chunk_text_returns_bounded_overlapping_chunks() -> None:
    text = ("A meaningful paragraph about document intelligence.\n" * 80).strip()

    chunks = chunk_text(text, target_chars=180, overlap_chars=30)

    assert len(chunks) > 1
    assert all(0 < len(chunk.text) <= 180 for chunk in chunks)
    assert chunks[0].index == 0
    assert chunks[-1].end <= len(text)
    assert chunks[1].start < chunks[0].end


def test_chunk_text_handles_empty_input() -> None:
    assert chunk_text("   ") == []
