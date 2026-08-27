import logging
from typing import Protocol

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db.base import new_id
from app.integrations.crm.dto import CRMAccount, CRMContact, CRMLead, CRMOpportunity, CRMTask, CRMTaskCommand
from app.integrations.crm.suitecrm_mapper import SuiteCRMMapper
from app.models.entities import Account, Contact, Lead, Opportunity, Task

logger = logging.getLogger(__name__)


class CRMError(AppError):
    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(code, message, status_code)


class CRMAuthenticationError(CRMError):
    def __init__(self, message: str = "CRM authentication failed") -> None:
        super().__init__("CRM_AUTHENTICATION_ERROR", message, 502)


class CRMResourceNotFound(CRMError):
    def __init__(self, resource: str) -> None:
        super().__init__("CRM_RESOURCE_NOT_FOUND", f"{resource} was not found in the configured CRM", 404)


class CRMValidationError(CRMError):
    def __init__(self, message: str) -> None:
        super().__init__("CRM_VALIDATION_ERROR", message, 422)


class CRMRateLimitError(CRMError):
    def __init__(self) -> None:
        super().__init__("CRM_RATE_LIMITED", "The CRM provider rate limit was reached", 503)


class CRMUnavailableError(CRMError):
    def __init__(self, message: str = "The CRM provider is unavailable") -> None:
        super().__init__("CRM_UNAVAILABLE", message, 503)


class CRMConflictError(CRMError):
    def __init__(self, message: str) -> None:
        super().__init__("CRM_CONFLICT", message, 409)


class CRMConnector(Protocol):
    async def health(self) -> dict[str, object]: ...
    async def get_lead(self, lead_id: str) -> CRMLead: ...
    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> CRMLead: ...
    async def get_account(self, account_id: str) -> CRMAccount: ...
    async def get_opportunity(self, opportunity_id: str) -> CRMOpportunity: ...
    async def update_opportunity(self, opportunity_id: str, values: dict[str, object], idempotency_key: str) -> CRMOpportunity: ...
    async def create_task(self, command: CRMTaskCommand, idempotency_key: str) -> CRMTask: ...
    async def update_contact(self, contact_id: str, values: dict[str, object], idempotency_key: str) -> CRMContact: ...
    async def list_accounts(self) -> list[CRMAccount]: ...


class LocalCRMConnector:
    def __init__(self, session: AsyncSession, organization_id: str) -> None:
        self.session = session
        self.organization_id = organization_id

    async def health(self) -> dict[str, object]:
        return {"status": "CONNECTED", "provider": "local", "latencyMs": 0}

    async def get_lead(self, lead_id: str) -> CRMLead:
        item = await self.session.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == self.organization_id).with_for_update())
        if item is None:
            raise CRMResourceNotFound("Lead")
        return CRMLead(id=item.id, account_id=item.account_id, owner_id=item.owner_id, status=item.status, email=item.email)

    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> CRMLead:
        del idempotency_key
        item = await self.session.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == self.organization_id).with_for_update())
        if item is None:
            raise CRMResourceNotFound("Lead")
        for key in {"status", "score", "owner_id", "phone", "job_title"} & values.keys():
            setattr(item, key, values[key])
        return CRMLead(id=item.id, account_id=item.account_id, owner_id=item.owner_id, status=item.status, email=item.email)

    async def get_account(self, account_id: str) -> CRMAccount:
        item = await self.session.scalar(select(Account).where(Account.id == account_id, Account.organization_id == self.organization_id))
        if item is None:
            raise CRMResourceNotFound("Account")
        return CRMAccount(id=item.id, name=item.name, industry=item.industry)

    async def get_opportunity(self, opportunity_id: str) -> CRMOpportunity:
        item = await self.session.scalar(select(Opportunity).where(Opportunity.id == opportunity_id, Opportunity.organization_id == self.organization_id).with_for_update())
        if item is None:
            raise CRMResourceNotFound("Opportunity")
        return CRMOpportunity(id=item.id, stage=item.stage, amount=item.amount, account_id=item.account_id)

    async def update_opportunity(self, opportunity_id: str, values: dict[str, object], idempotency_key: str) -> CRMOpportunity:
        del idempotency_key
        item = await self.session.scalar(select(Opportunity).where(Opportunity.id == opportunity_id, Opportunity.organization_id == self.organization_id).with_for_update())
        if item is None:
            raise CRMResourceNotFound("Opportunity")
        for key in {"stage", "probability", "amount"} & values.keys():
            setattr(item, key, values[key])
        return CRMOpportunity(id=item.id, stage=item.stage, amount=item.amount, account_id=item.account_id)

    async def create_task(self, command: CRMTaskCommand, idempotency_key: str) -> CRMTask:
        del idempotency_key
        item = Task(
            id=new_id(), organization_id=self.organization_id, account_id=command.account_id,
            lead_id=command.lead_id, title=command.title, description=command.description,
            priority=command.priority, owner_id=command.owner_id, due_date=command.due_date,
            status=command.status, category=command.category,
        )
        self.session.add(item)
        return CRMTask(id=item.id, title=item.title, status=item.status)

    async def update_contact(self, contact_id: str, values: dict[str, object], idempotency_key: str) -> CRMContact:
        del idempotency_key
        item = await self.session.scalar(select(Contact).where(Contact.id == contact_id, Contact.organization_id == self.organization_id).with_for_update())
        if item is None:
            raise CRMResourceNotFound("Contact")
        for key in {"first_name", "last_name", "job_title", "email", "phone", "is_primary"} & values.keys():
            setattr(item, key, values[key])
        return CRMContact(id=item.id, first_name=item.first_name, last_name=item.last_name, email=item.email)

    async def list_accounts(self) -> list[CRMAccount]:
        items = (await self.session.scalars(select(Account).where(Account.organization_id == self.organization_id))).all()
        return [CRMAccount(id=item.id, name=item.name, industry=item.industry) for item in items]


class MockCRMConnector:
    async def health(self) -> dict[str, object]:
        return {"status": "SIMULATED", "provider": "mock", "latencyMs": 0}

    async def get_lead(self, lead_id: str) -> CRMLead:
        return CRMLead(id=lead_id, status="SIMULATED", simulated=True)

    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> CRMLead:
        del idempotency_key
        return CRMLead(id=lead_id, status=str(values.get("status", "SIMULATED")), simulated=True)

    async def get_account(self, account_id: str) -> CRMAccount:
        return CRMAccount(id=account_id, name="SIMULATED", simulated=True)

    async def get_opportunity(self, opportunity_id: str) -> CRMOpportunity:
        return CRMOpportunity(id=opportunity_id, stage="SIMULATED", simulated=True)

    async def update_opportunity(self, opportunity_id: str, values: dict[str, object], idempotency_key: str) -> CRMOpportunity:
        del idempotency_key
        return CRMOpportunity(id=opportunity_id, stage=str(values.get("stage", "SIMULATED")), simulated=True)

    async def create_task(self, command: CRMTaskCommand, idempotency_key: str) -> CRMTask:
        return CRMTask(id=f"simulated:{idempotency_key}", title=command.title, status="SIMULATED", simulated=True)

    async def update_contact(self, contact_id: str, values: dict[str, object], idempotency_key: str) -> CRMContact:
        del idempotency_key
        return CRMContact(id=contact_id, first_name=str(values.get("first_name")) if values.get("first_name") else None, last_name=str(values.get("last_name")) if values.get("last_name") else None, email=str(values.get("email")) if values.get("email") else None, simulated=True)

    async def list_accounts(self) -> list[CRMAccount]:
        return []


class SuiteCRMConnector:
    def __init__(self, request_id: str, correlation_id: str) -> None:
        settings = get_settings()
        self.base_url = str(settings.suitecrm_base_url).rstrip("/")
        self.client_id = str(settings.suitecrm_client_id)
        self.client_secret = str(settings.suitecrm_client_secret)
        self.request_id = request_id
        self.correlation_id = correlation_id
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=settings.suitecrm_timeout_seconds)
        self._token: str | None = None
        self.mapper = SuiteCRMMapper()

    async def _authenticate(self) -> str:
        if self._token:
            return self._token
        try:
            response = await self.client.post("/Api/access_token", data={"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.client_secret})
        except httpx.HTTPError as exc:
            raise CRMUnavailableError() from exc
        if response.status_code in {401, 403}:
            raise CRMAuthenticationError()
        if not response.is_success:
            raise CRMUnavailableError("SuiteCRM OAuth endpoint is unavailable")
        token = response.json().get("access_token")
        if not token:
            raise CRMAuthenticationError("SuiteCRM returned no access token")
        self._token = str(token)
        return self._token

    async def _request(self, method: str, path: str, *, json: dict[str, object] | None = None, idempotency_key: str | None = None) -> dict[str, object]:
        token = await self._authenticate()
        headers = {"Authorization": f"Bearer {token}", "X-Request-ID": self.request_id, "X-Correlation-ID": self.correlation_id}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        try:
            response = await self.client.request(method, path, json=json, headers=headers)
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise CRMUnavailableError() from exc
        logger.info("suitecrm_request method=%s path=%s status=%s request_id=%s correlation_id=%s", method, path, response.status_code, self.request_id, self.correlation_id)
        if response.status_code in {401, 403}:
            raise CRMAuthenticationError()
        if response.status_code == 404:
            raise CRMResourceNotFound(path)
        if response.status_code == 409:
            raise CRMConflictError("SuiteCRM rejected the write because the resource changed")
        if response.status_code == 429:
            raise CRMRateLimitError()
        if response.status_code in {400, 422}:
            raise CRMValidationError("SuiteCRM rejected the payload")
        if response.status_code >= 500:
            raise CRMUnavailableError()
        if not response.is_success:
            raise CRMError("CRM_PROVIDER_ERROR", "SuiteCRM request failed", 502)
        return dict(response.json()) if response.content else {}

    async def health(self) -> dict[str, object]:
        try:
            await self._request("GET", "/Api/V8/meta/modules")
            return {"status": "CONNECTED", "provider": "suitecrm"}
        except CRMError as exc:
            return {"status": "DEGRADED", "provider": "suitecrm", "error": exc.code}

    async def _get(self, module: str, resource_id: str) -> dict[str, object]:
        return await self._request("GET", f"/Api/V8/module/{module}/{resource_id}")

    async def _update(self, module: str, resource_id: str, values: dict[str, object], key: str) -> dict[str, object]:
        payload: dict[str, object] = {"data": {"type": module, "id": resource_id, "attributes": values}}
        return await self._request("PATCH", f"/Api/V8/module/{module}/{resource_id}", json=payload, idempotency_key=key)

    async def get_lead(self, lead_id: str) -> CRMLead:
        return self.mapper.lead(await self._get("Leads", lead_id))

    async def update_lead(self, lead_id: str, values: dict[str, object], idempotency_key: str) -> CRMLead:
        return self.mapper.lead(await self._update("Leads", lead_id, self.mapper.lead_update(values), idempotency_key))

    async def get_account(self, account_id: str) -> CRMAccount:
        return self.mapper.account(await self._get("Accounts", account_id))

    async def get_opportunity(self, opportunity_id: str) -> CRMOpportunity:
        return self.mapper.opportunity(await self._get("Opportunities", opportunity_id))

    async def update_opportunity(self, opportunity_id: str, values: dict[str, object], idempotency_key: str) -> CRMOpportunity:
        return self.mapper.opportunity(await self._update("Opportunities", opportunity_id, self.mapper.opportunity_update(values), idempotency_key))

    async def create_task(self, command: CRMTaskCommand, idempotency_key: str) -> CRMTask:
        payload: dict[str, object] = {"data": {"type": "Tasks", "attributes": self.mapper.task_create(command)}}
        return self.mapper.task(await self._request("POST", "/Api/V8/module/Tasks", json=payload, idempotency_key=idempotency_key))

    async def update_contact(self, contact_id: str, values: dict[str, object], idempotency_key: str) -> CRMContact:
        return self.mapper.contact(await self._update("Contacts", contact_id, self.mapper.contact_update(values), idempotency_key))

    async def list_accounts(self) -> list[CRMAccount]:
        response = await self._request("GET", "/Api/V8/module/Accounts?page[size]=200")
        rows = response.get("data", [])
        if not isinstance(rows, list):
            raise CRMValidationError("SuiteCRM account list response is invalid")
        return [self.mapper.account({"data": row}) for row in rows if isinstance(row, dict)]


def get_crm_connector(session: AsyncSession, organization_id: str, request_id: str, correlation_id: str) -> CRMConnector:
    provider = get_settings().crm_provider
    if provider == "suitecrm":
        return SuiteCRMConnector(request_id, correlation_id)
    if provider == "mock" and get_settings().app_env != "test":
        return MockCRMConnector()
    return LocalCRMConnector(session, organization_id)
