from typing import Protocol

import httpx

from app.core.config import get_settings


class EmailProvider(Protocol):
    async def send(self, *, to: str, subject: str, body: str, idempotency_key: str) -> str: ...


class MockEmailProvider:
    async def send(self, *, to: str, subject: str, body: str, idempotency_key: str) -> str:
        del to, subject, body
        return f"simulated:{idempotency_key}"


class SendGridProvider:
    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = str(settings.sendgrid_api_key)
        self.from_email = str(settings.sendgrid_from_email)
        self.timeout = settings.provider_timeout_seconds

    async def send(self, *, to: str, subject: str, body: str, idempotency_key: str) -> str:
        payload = {"personalizations": [{"to": [{"email": to}]}], "from": {"email": self.from_email}, "subject": subject, "content": [{"type": "text/plain", "value": body}]}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post("https://api.sendgrid.com/v3/mail/send", json=payload, headers={"Authorization": f"Bearer {self.api_key}", "Idempotency-Key": idempotency_key})
        response.raise_for_status()
        return str(response.headers.get("X-Message-Id", idempotency_key))


def get_email_provider() -> EmailProvider:
    return SendGridProvider() if get_settings().email_provider == "sendgrid" else MockEmailProvider()
