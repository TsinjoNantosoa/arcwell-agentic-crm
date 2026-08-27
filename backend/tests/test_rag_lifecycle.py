import asyncio
import hashlib
from pathlib import Path

import pytest

from app.db.base import new_id
from app.db.session import SessionFactory
from app.models.entities import KnowledgeDocument
from app.rag.pipeline import ingest_knowledge_document_safely
from app.rag.vector_store import RetrievedChunk


class RecordingStore:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.deleted: list[str] = []
        self.indexed: dict[str, list[str]] = {}

    async def delete_document(self, *, organization_id: str, document_id: str) -> None:
        del organization_id
        self.deleted.append(document_id)
        self.indexed.pop(document_id, None)

    async def index_chunks(self, chunks):  # type: ignore[no-untyped-def]
        if self.fail:
            raise RuntimeError("provider unavailable with secret=redacted")
        if chunks:
            self.indexed[chunks[0].document_id] = [value.checksum for value in chunks]

    async def search(self, **kwargs):  # type: ignore[no-untyped-def]
        del kwargs
        return [RetrievedChunk("test", 1, "evidence")]


async def create_document(path: Path) -> str:
    content = await asyncio.to_thread(path.read_bytes)
    document_id = new_id()
    async with SessionFactory() as session:
        session.add(KnowledgeDocument(id=document_id, organization_id="org-arcwell-demo", filename=path.name, mime_type="text/plain", size_bytes=len(content), status="Processing", chunk_count=0, uploaded_by="usr-1", uploader_name="Manager", access_level="Sales", storage_path=str(path), checksum=hashlib.sha256(content).hexdigest(), content_text=""))
        await session.commit()
    return document_id


@pytest.mark.anyio
async def test_ingestion_failure_status_survives_rollback(tmp_path: Path) -> None:
    path = tmp_path / "failure.txt"
    path.write_text("valid content that reaches the failing vector provider", encoding="utf-8")
    document_id = await create_document(path)
    async with SessionFactory() as session:
        with pytest.raises(RuntimeError):
            await ingest_knowledge_document_safely(session, document_id, RecordingStore(fail=True))
    async with SessionFactory() as session:
        document = await session.get(KnowledgeDocument, document_id)
        assert document and document.status == "Failed" and document.error == "RuntimeError: document ingestion failed"
        assert "secret" not in document.error


@pytest.mark.anyio
async def test_reindex_removes_old_vectors(tmp_path: Path) -> None:
    path = tmp_path / "reindex.txt"
    path.write_text("first version policy text", encoding="utf-8")
    document_id = await create_document(path)
    store = RecordingStore()
    async with SessionFactory() as session:
        await ingest_knowledge_document_safely(session, document_id, store)
    version_one = list(store.indexed[document_id])
    path.write_text("second version with entirely different evidence", encoding="utf-8")
    async with SessionFactory() as session:
        document = await session.get(KnowledgeDocument, document_id)
        assert document
        document.checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        await session.commit()
        await ingest_knowledge_document_safely(session, document_id, store)
    assert store.deleted.count(document_id) == 2
    assert store.indexed[document_id] != version_one
