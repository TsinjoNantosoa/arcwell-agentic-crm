import hashlib
import math
import uuid
from dataclasses import dataclass
from typing import Protocol

from qdrant_client import AsyncQdrantClient, models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.entities import KnowledgeDocument


@dataclass(frozen=True)
class RetrievedChunk:
    document: str
    page: int
    excerpt: str


class VectorStore(Protocol):
    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]: ...


class DatabaseVectorStore:
    """Deterministic local adapter; Qdrant adapter can replace it without changing callers."""

    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]:
        allowed = ["Sales", "Public"] if role == "SALES_REP" else ["Sales", "Public", "Manager", "Admin"]
        result = await session.scalars(select(KnowledgeDocument).where(KnowledgeDocument.organization_id == organization_id, KnowledgeDocument.status == "Indexed", KnowledgeDocument.access_level.in_(allowed)).limit(limit))
        return [RetrievedChunk(document=item.filename, page=1, excerpt=(item.content_text or "Indexed policy evidence")[:180]) for item in result]


class QdrantVectorStore:
    """Tenant-filtered Qdrant adapter; embeddings are replaceable independently."""

    def __init__(self, url: str, collection: str = "arcwell_knowledge") -> None:
        self.client = AsyncQdrantClient(url=url)
        self.collection = collection

    @staticmethod
    def _local_embedding(text: str, dimensions: int = 384) -> list[float]:
        vector = [0.0] * dimensions
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode()).digest()
            vector[int.from_bytes(digest[:2], "big") % dimensions] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

    async def ensure_collection(self) -> None:
        if not await self.client.collection_exists(self.collection):
            await self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
            )

    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]:
        del session
        allowed = ["Sales", "Public"] if role == "SALES_REP" else ["Sales", "Public", "Manager", "Admin"]
        await self.ensure_collection()
        result = await self.client.query_points(
            collection_name=self.collection,
            query=self._local_embedding(query),
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(key="organization_id", match=models.MatchValue(value=organization_id)),
                    models.FieldCondition(key="access_level", match=models.MatchAny(any=allowed)),
                ]
            ),
            limit=limit,
            with_payload=True,
        )
        return [
            RetrievedChunk(
                document=str(point.payload.get("document", "Knowledge document")),
                page=int(point.payload.get("page", 1)),
                excerpt=str(point.payload.get("excerpt", "")),
            )
            for point in result.points
            if point.payload is not None
        ]

    async def index_document(self, document: KnowledgeDocument) -> None:
        await self.ensure_collection()
        words = document.content_text.split()
        chunks = [" ".join(words[index : index + 120]) for index in range(0, len(words), 120)] or [document.filename]
        await self.client.upsert(
            collection_name=self.collection,
            points=[
                models.PointStruct(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{document.id}:{index}")),
                    vector=self._local_embedding(chunk),
                    payload={
                        "organization_id": document.organization_id,
                        "access_level": document.access_level,
                        "document": document.filename,
                        "page": index + 1,
                        "excerpt": chunk[:500],
                    },
                )
                for index, chunk in enumerate(chunks)
            ],
        )


settings = get_settings()
vector_store: VectorStore = QdrantVectorStore(settings.qdrant_url) if settings.vector_store_provider == "qdrant" else DatabaseVectorStore()
