from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import new_id
from app.models.entities import KnowledgeChunk, KnowledgeDocument
from app.rag.chunking import chunk_sections
from app.rag.parsers import parser_for
from app.rag.vector_store import VectorStore, vector_store


async def ingest_knowledge_document(session: AsyncSession, document: KnowledgeDocument, store: VectorStore = vector_store) -> list[KnowledgeChunk]:
    path = Path(document.storage_path)
    try:
        sections = parser_for(path).parse(path)
        chunks_data = chunk_sections(sections, document.checksum)
        if not chunks_data:
            raise ValueError("No extractable text was found in the document")
        await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id, KnowledgeChunk.organization_id == document.organization_id))
        chunks = [
            KnowledgeChunk(
                id=new_id(),
                organization_id=document.organization_id,
                document_id=document.id,
                filename=document.filename,
                page=chunk.page,
                chunk_index=chunk.index,
                text=chunk.text,
                access_level=document.access_level,
                checksum=chunk.checksum,
            )
            for chunk in chunks_data
        ]
        session.add_all(chunks)
        await session.flush()
        await store.index_chunks(chunks)
        document.content_text = "\n".join(section.text for section in sections)
        document.status = "Indexed"
        document.chunk_count = len(chunks)
        document.indexed_at = datetime.now(UTC)
        document.error = None
        return chunks
    except Exception as exc:
        document.status = "Failed"
        document.error = f"{type(exc).__name__}: {exc}"[:1000]
        raise
