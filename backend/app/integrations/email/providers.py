from typing import Protocol


class EmailProvider(Protocol):
    async def send(self, *, to: str, subject: str, body: str, idempotency_key: str) -> str: ...


class MockEmailProvider:
    async def send(self, *, to: str, subject: str, body: str, idempotency_key: str) -> str:
        return f"simulated:{idempotency_key}"


class SendGridProvider(MockEmailProvider):
    """Configuration-ready boundary; sending remains gated by the policy service."""
