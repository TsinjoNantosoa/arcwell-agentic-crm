import hashlib
from dataclasses import dataclass

from app.rag.parsers import ParsedSection


@dataclass(frozen=True)
class ChunkData:
    page: int
    index: int
    text: str
    checksum: str


def chunk_sections(sections: list[ParsedSection], document_checksum: str, *, size: int = 180, overlap: int = 30) -> list[ChunkData]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Chunk size must be positive and overlap smaller than size")
    chunks: list[ChunkData] = []
    step = size - overlap
    for section in sections:
        words = section.text.split()
        for start in range(0, len(words), step):
            text = " ".join(words[start : start + size]).strip()
            if not text:
                continue
            index = len(chunks)
            checksum = hashlib.sha256(f"{document_checksum}:{section.page}:{index}:{text}".encode()).hexdigest()
            chunks.append(ChunkData(page=section.page, index=index, text=text, checksum=checksum))
            if start + size >= len(words):
                break
    return chunks
