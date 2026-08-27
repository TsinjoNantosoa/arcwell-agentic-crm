import hashlib
import math
from dataclasses import dataclass
from typing import Protocol

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.observability import AI_REQUESTS, AI_TOKENS
from app.services.model_pricing import ModelPricingRegistry


@dataclass(frozen=True)
class EmbeddingBatch:
    vectors: list[list[float]]
    input_tokens: int
    estimated_cost: float


class EmbeddingProvider(Protocol):
    name: str
    dimensions: int

    async def embed(self, texts: list[str]) -> EmbeddingBatch: ...


class MockEmbeddingProvider:
    """Deterministic embeddings reserved for tests and explicit demo mode."""

    name = "mock"
    dimensions = 384

    async def embed(self, texts: list[str]) -> EmbeddingBatch:
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self.dimensions
            for token in text.lower().split():
                digest = hashlib.sha256(token.encode()).digest()
                vector[int.from_bytes(digest[:2], "big") % self.dimensions] += 1.0
            norm = math.sqrt(sum(value * value for value in vector)) or 1.0
            vectors.append([value / norm for value in vector])
        tokens = sum(max(1, len(text) // 4) for text in texts)
        return EmbeddingBatch(vectors=vectors, input_tokens=tokens, estimated_cost=0.0)


class OpenAIEmbeddingProvider:
    name = "openai"
    dimensions = 1536

    def __init__(self) -> None:
        settings = get_settings()
        self.model = settings.openai_embedding_model
        self.client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.provider_timeout_seconds, max_retries=2)

    async def embed(self, texts: list[str]) -> EmbeddingBatch:
        if not texts:
            return EmbeddingBatch([], 0, 0.0)
        response = await self.client.embeddings.create(model=self.model, input=texts)
        vectors = [item.embedding for item in response.data]
        tokens = response.usage.total_tokens
        AI_REQUESTS.labels("embedding", self.name, "success").inc()
        AI_TOKENS.labels("input").inc(tokens)
        return EmbeddingBatch(vectors=vectors, input_tokens=tokens, estimated_cost=ModelPricingRegistry.estimate(provider=self.name, input_tokens=tokens, embedding=True))


def get_embedding_provider() -> EmbeddingProvider:
    return OpenAIEmbeddingProvider() if get_settings().embedding_provider == "openai" else MockEmbeddingProvider()
