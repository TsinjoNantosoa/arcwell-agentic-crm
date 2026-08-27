from typing import Protocol

import httpx

from app.core.config import get_settings


class CRMConnector(Protocol):
    async def health(self) -> dict[str, object]: ...
    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> dict[str, object]: ...
    async def create_task(self, values: dict[str, object], idempotency_key: str) -> dict[str, object]: ...


class MockCRMConnector:
    async def health(self) -> dict[str, object]:
        return {"status": "SIMULATED", "latencyMs": 84}

    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> dict[str, object]:
        return {"id": lead_id, **values, "idempotencyKey": idempotency_key}

    async def create_task(self, values: dict[str, object], idempotency_key: str) -> dict[str, object]:
        return {**values, "idempotencyKey": idempotency_key}


class SuiteCRMConnector(MockCRMConnector):
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.suitecrm_base_url:
            raise ValueError("SUITECRM_BASE_URL is required when CRM_PROVIDER=suitecrm")
        self.base_url = settings.suitecrm_base_url
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=10.0)

    async def health(self) -> dict[str, object]:
        response = await self.client.get("/Api/V8/meta/modules")
        return {"status": "CONNECTED" if response.is_success else "DEGRADED", "latencyMs": int(response.elapsed.total_seconds() * 1000)}


def get_crm_connector() -> CRMConnector:
    return SuiteCRMConnector() if get_settings().crm_provider == "suitecrm" else MockCRMConnector()
