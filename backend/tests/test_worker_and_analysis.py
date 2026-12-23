import re
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.db.session import SessionFactory
from app.models.entities import ApprovalRequest
from app.workers import tasks
from app.workers.celery_app import celery_app

COMPOSE = Path(__file__).resolve().parents[2] / "docker-compose.yml"


def test_compose_worker_consumes_every_routed_queue() -> None:
    match = re.search(r'"-Q", "([^"]+)"', COMPOSE.read_text(encoding="utf-8"))
    assert match, "The worker must list its queues explicitly"
    routed = {route["queue"] for route in celery_app.conf.task_routes.values()}
    assert routed | {"celery"} <= set(match.group(1).split(","))


def test_task_runner_releases_pooled_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    class RecordingEngine:
        async def dispose(self) -> None:
            calls.append("disposed")

    async def succeed() -> None:
        calls.append("ran")

    async def fail() -> None:
        raise ValueError("task failed")

    monkeypatch.setattr(tasks, "engine", RecordingEngine())
    tasks.run_async(succeed())
    with pytest.raises(ValueError, match="task failed"):
        tasks.run_async(fail())
    assert calls == ["ran", "disposed", "disposed"]


async def test_repeated_analysis_is_readable_and_queues_one_decision(client: AsyncClient, manager_headers: dict[str, str]) -> None:
    for _ in range(2):
        response = await client.post("/api/v1/ai/accounts/2/analyze", headers=manager_headers)
        assert response.status_code == 200, response.text
    body = response.json()
    assert 1 < body["confidence"] <= 100
    assert "{" not in body["summary"]
    async with SessionFactory() as session:
        rows = (await session.execute(select(ApprovalRequest.resource_id, func.count()).where(ApprovalRequest.status == "PENDING", ApprovalRequest.requested_by == "Account Intelligence Agent", ApprovalRequest.tool_name == "update_lead_proposal").group_by(ApprovalRequest.resource_id))).all()
    assert all(count == 1 for _, count in rows)
