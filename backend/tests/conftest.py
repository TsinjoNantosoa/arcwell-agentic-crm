import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./arcwell_test.db")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("CRM_PROVIDER", "mock")
os.environ.setdefault("DOCUMENT_STORAGE_PATH", "storage/test-documents")

import pytest
from anyio import Path
from httpx import ASGITransport, AsyncClient

from app.db.base import Base
from app.db.session import engine
from app.main import app
from scripts.seed_demo import seed


@pytest.fixture(scope="session", autouse=True)
async def database():
    path = Path("arcwell_test.db")
    if await path.exists():
        await path.unlink()
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await seed()
    yield
    await engine.dispose()
    if await path.exists():
        await path.unlink()


@pytest.fixture
async def client(database):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as value:
        yield value


@pytest.fixture
async def manager_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login", json={"email": "manager@arcwell.demo", "password": "demo123"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


@pytest.fixture
async def sales_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login", json={"email": "sales@arcwell.demo", "password": "demo123"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}
