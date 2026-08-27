from datetime import date
from types import SimpleNamespace

import httpx
import pytest

import app.integrations.crm.connector as connector_module
from app.integrations.crm.connector import (
    CRMAuthenticationError,
    CRMConflictError,
    CRMRateLimitError,
    CRMResourceNotFound,
    CRMUnavailableError,
    CRMValidationError,
    SuiteCRMConnector,
)
from app.integrations.crm.dto import CRMTaskCommand


def suite_payload(module: str, resource_id: str, **attributes: object) -> dict[str, object]:
    return {"data": {"type": module, "id": resource_id, "attributes": attributes}}


def make_connector(monkeypatch: pytest.MonkeyPatch, handler: httpx.AsyncBaseTransport) -> SuiteCRMConnector:
    settings = SimpleNamespace(suitecrm_base_url="https://crm.example.test", suitecrm_client_id="client", suitecrm_client_secret="secret", suitecrm_timeout_seconds=2.0)
    monkeypatch.setattr(connector_module, "get_settings", lambda: settings)
    connector = SuiteCRMConnector("req-1", "corr-1")
    connector.client = httpx.AsyncClient(base_url="https://crm.example.test", transport=handler)
    return connector


@pytest.mark.anyio
async def test_suitecrm_oauth_get_patch_and_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[httpx.Request] = []
    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/Api/access_token":
            return httpx.Response(200, json={"access_token": "token"})
        if request.method == "GET":
            return httpx.Response(200, json=suite_payload("Leads", "lead-1", status="CONTACTED", account_id="account-1", assigned_user_id="owner-1", email1="lead@example.test"))
        assert b'"status":"QUALIFIED"' in request.content
        return httpx.Response(200, json=suite_payload("Leads", "lead-1", status="QUALIFIED", account_id="account-1", assigned_user_id="owner-1", email1="lead@example.test"))
    connector = make_connector(monkeypatch, httpx.MockTransport(handler))
    lead = await connector.get_lead("lead-1")
    updated = await connector.update_lead("lead-1", {"status": "QUALIFIED"}, "idem-1")
    assert lead.status == "CONTACTED" and lead.owner_id == "owner-1"
    assert updated.status == "QUALIFIED"
    assert requests[1].headers["x-request-id"] == "req-1"
    assert requests[2].headers["idempotency-key"] == "idem-1"


@pytest.mark.anyio
async def test_suitecrm_opportunity_and_task_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/Api/access_token":
            return httpx.Response(200, json={"access_token": "token"})
        if request.url.path.endswith("/Tasks"):
            assert b'"date_due":"2026-09-01"' in request.content
            return httpx.Response(201, json=suite_payload("Tasks", "task-1", name="Follow up", status="Not Started"))
        stage = "Closed Won" if request.method == "PATCH" else "Proposal"
        if request.method == "PATCH":
            assert b'"sales_stage":"Closed Won"' in request.content
        return httpx.Response(200, json=suite_payload("Opportunities", "opp-1", sales_stage=stage, amount="1250.50", account_id="account-1"))
    connector = make_connector(monkeypatch, httpx.MockTransport(handler))
    opportunity = await connector.get_opportunity("opp-1")
    updated = await connector.update_opportunity("opp-1", {"stage": "Closed Won"}, "idem-2")
    task = await connector.create_task(CRMTaskCommand(account_id="account-1", title="Follow up", due_date=date(2026, 9, 1)), "idem-3")
    assert str(opportunity.amount) == "1250.50"
    assert updated.stage == "Closed Won"
    assert task.id == "task-1"


@pytest.mark.anyio
async def test_suitecrm_oauth_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    connector = make_connector(monkeypatch, httpx.MockTransport(lambda request: httpx.Response(401)))
    with pytest.raises(CRMAuthenticationError):
        await connector.get_lead("lead-1")


@pytest.mark.anyio
@pytest.mark.parametrize("status,error", [(404, CRMResourceNotFound), (401, CRMAuthenticationError), (409, CRMConflictError), (422, CRMValidationError), (429, CRMRateLimitError), (500, CRMUnavailableError)])
async def test_suitecrm_provider_errors(monkeypatch: pytest.MonkeyPatch, status: int, error: type[Exception]) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"access_token": "token"}) if request.url.path == "/Api/access_token" else httpx.Response(status)
    connector = make_connector(monkeypatch, httpx.MockTransport(handler))
    with pytest.raises(error):
        await connector.get_lead("lead-1")
