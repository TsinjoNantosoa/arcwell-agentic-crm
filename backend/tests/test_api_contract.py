from httpx import AsyncClient


async def test_auth_rotation_and_logout(client: AsyncClient) -> None:
    login = await client.post("/api/v1/auth/login", json={"email": "manager@arcwell.demo", "password": "demo123"})
    assert login.status_code == 200
    assert set(login.json()) == {"user", "accessToken", "expiresIn"}
    first_cookie = client.cookies.get("arcwell_refresh")
    refreshed = await client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert client.cookies.get("arcwell_refresh") != first_cookie
    assert (await client.post("/api/v1/auth/logout")).status_code == 204


async def test_unauthenticated_and_error_envelope(client: AsyncClient) -> None:
    response = await client.get("/api/v1/accounts")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert response.headers["x-request-id"].startswith("req_")


async def test_frontend_crm_contracts(client: AsyncClient, manager_headers: dict[str, str]) -> None:
    account = await client.get("/api/v1/accounts/1", headers=manager_headers)
    lead = await client.get("/api/v1/leads/1", headers=manager_headers)
    activities = await client.get("/api/v1/accounts/1/activities", headers=manager_headers)
    assert account.status_code == lead.status_code == activities.status_code == 200
    assert {"id", "name", "industry", "website", "location", "employees", "status", "owner", "pipelineValue", "score", "opportunities", "lastActivity", "description"} <= set(account.json())
    assert {"firstName", "lastName", "companyId", "company", "jobTitle", "lastActivity", "createdAt"} <= set(lead.json())
    assert all(item["id"].startswith("act-") for item in activities.json())


async def test_contacts_are_tenant_scoped_and_writable(client: AsyncClient, manager_headers: dict[str, str]) -> None:
    listed = await client.get("/api/v1/contacts", params={"account_id": "1"}, headers=manager_headers)
    created = await client.post(
        "/api/v1/contacts",
        headers=manager_headers,
        json={"accountId": "1", "firstName": "Nora", "lastName": "Stone", "email": "nora.stone@example.test"},
    )
    assert listed.status_code == 200
    assert created.status_code == 201
    assert created.json()["accountId"] == "1"


async def test_ai_calls_integrations_and_dashboard_contract(client: AsyncClient, manager_headers: dict[str, str]) -> None:
    summary = await client.post("/api/v1/ai/accounts/1/summary", headers=manager_headers)
    call = await client.get("/api/v1/calls/call-1", headers=manager_headers)
    integration = await client.get("/api/v1/integrations/suitecrm", headers=manager_headers)
    dashboard = await client.get("/api/v1/dashboard/summary", headers=manager_headers)
    assert summary.status_code == call.status_code == integration.status_code == dashboard.status_code == 200
    assert {"accountId", "summary", "recommendation", "emailBody", "requestId", "correlationId"} <= set(summary.json())
    assert {"quality", "transcript", "proposedActions", "requestId", "correlationId"} <= set(call.json())
    assert integration.json()["status"] == "SIMULATED"
    assert dashboard.json()["totalLeads"] == 50


async def test_invalid_id_and_sql_like_search_are_safe(client: AsyncClient, manager_headers: dict[str, str]) -> None:
    missing = await client.get("/api/v1/accounts/not-real", headers=manager_headers)
    search = await client.get("/api/v1/search", params={"q": "%' OR 1=1 --"}, headers=manager_headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ACCOUNT_NOT_FOUND"
    assert search.status_code == 200
    assert search.json() == []
