import uuid
from dataclasses import dataclass
from typing import Protocol

from qdrant_client import AsyncQdrantClient, models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.entities import KnowledgeChunk
from app.rag.embeddings import EmbeddingProvider, get_embedding_provider


@dataclass(frozen=True)
class RetrievedChunk:
    document: str
    page: int
    excerpt: str
    score: float = 0.0


class VectorStore(Protocol):
    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]: ...

    async def index_chunks(self, chunks: list[KnowledgeChunk]) -> None: ...

    async def delete_document(self, *, organization_id: str, document_id: str) -> None: ...


def allowed_access_levels(role: str) -> list[str]:
    return ["Sales", "Public"] if role == "SALES_REP" else ["Sales", "Public", "Manager", "Admin"]


class DatabaseVectorStore:
    """PostgreSQL fallback with tenant/access filtering and lexical ranking."""

    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]:
        candidates = (
            await session.scalars(
                select(KnowledgeChunk).where(
                    KnowledgeChunk.organization_id == organization_id,
                    KnowledgeChunk.access_level.in_(allowed_access_levels(role)),
                )
            )
        ).all()
        terms = {term.lower() for term in query.split() if len(term) > 2}
        ranked = sorted(candidates, key=lambda item: sum(item.text.lower().count(term) for term in terms), reverse=True)
        return [RetrievedChunk(item.filename, item.page, item.text[:700], float(sum(item.text.lower().count(term) for term in terms))) for item in ranked[:limit]]

    async def index_chunks(self, chunks: list[KnowledgeChunk]) -> None:
        del chunks

    async def delete_document(self, *, organization_id: str, document_id: str) -> None:
        del organization_id, document_id


class QdrantVectorStore:
    def __init__(self, url: str, embedding_provider: EmbeddingProvider | None = None, collection: str = "arcwell_knowledge", timeout_seconds: float = 30.0) -> None:
        self.client = AsyncQdrantClient(url=url, timeout=timeout_seconds)
        self.embedding_provider = embedding_provider or get_embedding_provider()
        self.collection = f"{collection}_{self.embedding_provider.name}_{self.embedding_provider.dimensions}"

    async def ensure_collection(self) -> None:
        if not await self.client.collection_exists(self.collection):
            await self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(size=self.embedding_provider.dimensions, distance=models.Distance.COSINE),
            )

    async def search(self, *, organization_id: str, role: str, query: str, session: AsyncSession, limit: int = 5) -> list[RetrievedChunk]:
        del session
        await self.ensure_collection()
        embedding = await self.embedding_provider.embed([query])
        result = await self.client.query_points(
            collection_name=self.collection,
            query=embedding.vectors[0],
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(key="organization_id", match=models.MatchValue(value=organization_id)),
                    models.FieldCondition(key="access_level", match=models.MatchAny(any=allowed_access_levels(role))),
                ]
            ),
            limit=limit,
            with_payload=True,
        )
        return [
            RetrievedChunk(
                document=str(point.payload.get("filename", "Knowledge document")),
                page=int(point.payload.get("page", 1)),
                excerpt=str(point.payload.get("text", "")),
                score=float(point.score),
            )
            for point in result.points
            if point.payload is not None
        ]

    async def index_chunks(self, chunks: list[KnowledgeChunk]) -> None:
        if not chunks:
            return
        await self.ensure_collection()
        embedding = await self.embedding_provider.embed([chunk.text for chunk in chunks])
        await self.client.upsert(
            collection_name=self.collection,
            points=[
                models.PointStruct(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, chunk.id)),
                    vector=embedding.vectors[index],
                    payload={
                        "organization_id": chunk.organization_id,
                        "document_id": chunk.document_id,
                        "access_level": chunk.access_level,
                        "filename": chunk.filename,
                        "page": chunk.page,
                        "chunk_index": chunk.chunk_index,
                        "text": chunk.text,
                        "checksum": chunk.checksum,
                    },
                )
                for index, chunk in enumerate(chunks)
            ],
        )

    async def delete_document(self, *, organization_id: str, document_id: str) -> None:
        await self.ensure_collection()
        await self.client.delete(
            collection_name=self.collection,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(key="organization_id", match=models.MatchValue(value=organization_id)),
                        models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)),
                    ]
                )
            ),
            wait=True,
        )


settings = get_settings()
vector_store: VectorStore = QdrantVectorStore(settings.qdrant_url, timeout_seconds=settings.qdrant_timeout_seconds) if settings.vector_store_provider == "qdrant" else DatabaseVectorStore()
