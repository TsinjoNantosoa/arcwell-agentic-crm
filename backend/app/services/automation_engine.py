from datetime import UTC, datetime
from time import perf_counter
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import new_id
from app.models.entities import Automation, AutomationNodeRun, AutomationRun
from app.observability import AUTOMATION_RUNS


async def execute_automation_node(node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    started = perf_counter()
    node.status = "RUNNING"
    node.input = payload
    try:
        name = node.name.lower()
        if "validate" in name:
            if not payload:
                raise ValueError("Event payload is empty")
            output: dict[str, object] = {"valid": True}
        elif "deduplicate" in name:
            output = {"duplicate": False}
        elif "score" in name:
            output = {"score": min(100, 40 + len(payload) * 5)}
        elif "classif" in name:
            output = {"classification": str(payload.get("event", "unknown"))}
        elif "audit" in name:
            output = {"audited": True, "fields": sorted(payload)}
        else:
            output = {"processed": True, "step": node.name}
        node.status = "SUCCESS"
        node.output = output
        node.error = None
        return output
    except Exception as exc:
        node.status = "FAILED"
        node.error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        node.duration_ms = int((perf_counter() - started) * 1000)


async def execute_automation(session: AsyncSession, automation: Automation, *, payload: dict[str, object], external_event_id: str, request_id: str, correlation_id: str, signature_status: str = "VALID") -> AutomationRun:
    existing = await session.scalar(select(AutomationRun).where(AutomationRun.idempotency_key == f"{automation.id}:{external_event_id}"))
    if existing is not None:
        return cast(AutomationRun, existing)
    started = datetime.now(UTC)
    run = AutomationRun(id=new_id(), organization_id=automation.organization_id, automation_id=automation.id, request_id=request_id, correlation_id=correlation_id, external_event_id=external_event_id, idempotency_key=f"{automation.id}:{external_event_id}", signature_status=signature_status, status="RUNNING", started_at=started, duration_ms=0, trigger=automation.trigger)
    session.add(run)
    await session.flush()
    current_payload = payload
    try:
        for step in automation.steps:
            node = AutomationNodeRun(id=new_id(), automation_run_id=run.id, request_id=request_id, correlation_id=correlation_id, name=step, type="ACTION", status="PENDING", input={}, output={}, attempt=1, max_attempts=4)
            session.add(node)
            await session.flush()
            current_payload = {**current_payload, **await execute_automation_node(node, current_payload)}
        run.status = "SUCCESS"
        AUTOMATION_RUNS.labels("success").inc()
    except Exception as exc:
        run.status = "FAILED"
        run.error = f"{type(exc).__name__}: {exc}"
        automation.failures += 1
        AUTOMATION_RUNS.labels("failed").inc()
    run.finished_at = datetime.now(UTC)
    run.duration_ms = int((run.finished_at - started).total_seconds() * 1000)
    automation.executions += 1
    automation.last_run = run.finished_at.isoformat()
    total = max(1, automation.executions)
    automation.success_rate = round((total - automation.failures) * 100 / total, 2)
    return run


async def process_automation_event(session: AsyncSession, *, organization_id: str, event_type: str, external_event_id: str, payload: dict[str, object], request_id: str, correlation_id: str) -> list[AutomationRun]:
    automations = (await session.scalars(select(Automation).where(Automation.organization_id == organization_id, Automation.active.is_(True), Automation.trigger == event_type))).all()
    return [await execute_automation(session, automation, payload=payload, external_event_id=external_event_id, request_id=request_id, correlation_id=correlation_id) for automation in automations]
