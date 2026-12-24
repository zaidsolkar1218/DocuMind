from dataclasses import dataclass


@dataclass
class Chunk:
    index: int
    text: str
    start: int
    end: int


def chunk_text(text: str, target_chars: int = 1800, overlap_chars: int = 240) -> list[Chunk]:
    clean_text = text.strip()
    if not clean_text:
        return []
    chunks: list[Chunk] = []
    start = 0
    index = 0
    while start < len(clean_text):
        end = min(start + target_chars, len(clean_text))
        if end < len(clean_text):
            boundary = max(clean_text.rfind("\n", start, end), clean_text.rfind(". ", start, end))
            if boundary > start + target_chars // 2:
                end = boundary + (1 if clean_text[boundary] == "\n" else 2)
        value = clean_text[start:end].strip()
        if value:
            chunks.append(Chunk(index=index, text=value, start=start, end=end))
            index += 1
        if end >= len(clean_text):
            break
        start = max(end - overlap_chars, start + 1)
    return chunks

