from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime
from time import perf_counter
from typing import cast

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers import get_ai_provider
from app.db.base import new_id
from app.models.entities import AuditEvent, Automation, AutomationNodeRun, AutomationRun, Lead
from app.observability import AUTOMATION_RUNS
from app.services.crm_application import CRMApplicationService
from app.services.scoring import calculate_lead_score


class AutomationLeadPayload(BaseModel):  # type: ignore[misc]
    email: str
    phone: str = ""
    account_id: str
    lead_id: str | None = None
    title: str = "Follow up with new lead"
    owner_id: str | None = None
    signals: list[str] = Field(default_factory=list)
    engagement_score: int = Field(default=50, ge=0, le=100)
    semantic_score: int = Field(default=50, ge=0, le=100)

    @field_validator("email")  # type: ignore[untyped-decorator]
    @classmethod
    def valid_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
            raise ValueError("email is invalid")
        return normalized


NodeHandler = Callable[[AsyncSession, AutomationRun, AutomationNodeRun, dict[str, object]], Awaitable[dict[str, object]]]


async def validate_lead_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    del session, run, node
    validated = AutomationLeadPayload.model_validate(payload)
    return {"lead": validated.model_dump(mode="json")}


async def deduplicate_lead_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    del node
    lead = AutomationLeadPayload.model_validate(payload.get("lead", payload))
    conditions = [Lead.email == lead.email.lower()]
    if lead.phone:
        normalized_phone = "".join(value for value in lead.phone if value.isdigit())
        conditions.append(Lead.phone == normalized_phone)
    matched = await session.scalar(select(Lead).where(Lead.organization_id == run.organization_id, or_(*conditions)).limit(1))
    return {"duplicate": matched is not None, "matchedLeadId": matched.id if matched else None, "reason": "same normalized email or phone" if matched else "no tenant-scoped match"}


async def lead_score_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    del session, run, node
    lead = AutomationLeadPayload.model_validate(payload.get("lead", payload))
    score = calculate_lead_score(set(lead.signals), lead.engagement_score, lead.semantic_score)
    return {"leadScore": score.total, "scoreBreakdown": {"rule": score.rule_score, "engagement": score.engagement_score, "semantic": score.semantic_score, "factors": score.factors}}


async def enrich_lead_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    del session, run, node
    lead = AutomationLeadPayload.model_validate(payload.get("lead", payload))
    normalized = lead.model_dump(mode="json")
    normalized["phone"] = "".join(value for value in lead.phone if value.isdigit())
    return {"lead": normalized}


async def ai_classification_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    del session, run, node
    recommendation = await get_ai_provider().recommend(str(payload))
    return {"classification": recommendation.priority, "confidence": recommendation.confidence, "reason": recommendation.reason}


async def create_task_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    lead = AutomationLeadPayload.model_validate(payload.get("lead", payload))
    crm = CRMApplicationService(session, run.organization_id, f"{run.id}:{node.id}", run.correlation_id)
    task = await crm.create_task(account_id=lead.account_id, lead_id=lead.lead_id, title=lead.title, owner_id=lead.owner_id, due_date=date.today())
    return {"task": task.model_dump(mode="json"), "idempotencyKey": f"{run.id}:{node.id}"}


async def crm_action_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    return await create_task_handler(session, run, node, payload)


async def audit_handler(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    session.add(AuditEvent(id=new_id(), organization_id=run.organization_id, actor_user_id=None, actor_name="Automation Engine", event="AUTOMATION_NODE_AUDITED", resource_type="AutomationRun", resource_id=run.id, resource_label=run.id, action=node.name, before=None, after={"status": "SUCCESS"}, request_id=run.request_id, correlation_id=run.correlation_id, status="Success", metadata_json={"nodeId": node.id, "payloadKeys": sorted(payload)}))
    return {"audited": True}


NODE_HANDLERS: dict[str, NodeHandler] = {
    "VALIDATE_LEAD": validate_lead_handler,
    "VALIDATE": validate_lead_handler,
    "DEDUPLICATE_LEAD": deduplicate_lead_handler,
    "DEDUPLICATE": deduplicate_lead_handler,
    "LEAD_SCORE": lead_score_handler,
    "SCORE": lead_score_handler,
    "ENRICH": enrich_lead_handler,
    "AI_CLASSIFY": ai_classification_handler,
    "AI_CLASSIFICATION": ai_classification_handler,
    "CREATE_TASK": create_task_handler,
    "CRM_ACTION": crm_action_handler,
    "CRM_PROPOSAL": crm_action_handler,
    "AUDIT": audit_handler,
}


def node_handler_name(name: str) -> str:
    return "_".join(name.upper().replace("/", " ").replace("-", " ").split())


async def execute_automation_node(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun, payload: dict[str, object]) -> dict[str, object]:
    started = perf_counter()
    node.status = "RUNNING"
    node.input = payload
    try:
        handler = NODE_HANDLERS.get(node_handler_name(node.name))
        if handler is None:
            raise ValueError(f"No registered automation handler for {node.name}")
        output = await handler(session, run, node, payload)
        node.status = "SUCCESS"
        node.output = output
        node.error = None
        return output
    except Exception as exc:
        node.status = "FAILED"
        node.error = f"{type(exc).__name__}: {exc}"[:1000]
        raise
    finally:
        node.duration_ms = int((perf_counter() - started) * 1000)


async def continue_automation(session: AsyncSession, run: AutomationRun, payload: dict[str, object], *, start_at: int = 0) -> None:
    current_payload = payload
    for previous in run.nodes[:start_at]:
        current_payload = {**current_payload, **previous.output}
    for node in run.nodes[start_at:]:
        if node.status == "SUCCESS":
            current_payload = {**current_payload, **node.output}
            continue
        current_payload = {**current_payload, **await execute_automation_node(session, run, node, current_payload)}


async def execute_automation(session: AsyncSession, automation: Automation, *, payload: dict[str, object], external_event_id: str, request_id: str, correlation_id: str, signature_status: str = "VALID") -> AutomationRun:
    existing = await session.scalar(select(AutomationRun).where(AutomationRun.idempotency_key == f"{automation.id}:{external_event_id}"))
    if existing is not None:
        return cast(AutomationRun, existing)
    started = datetime.now(UTC)
    run_id = new_id()
    nodes = [AutomationNodeRun(id=new_id(), automation_run_id=run_id, request_id=request_id, correlation_id=correlation_id, name=step, type=node_handler_name(step), status="PENDING", input={}, output={}, attempt=1, max_attempts=4) for step in automation.steps]
    run = AutomationRun(id=run_id, organization_id=automation.organization_id, automation_id=automation.id, request_id=request_id, correlation_id=correlation_id, external_event_id=external_event_id, idempotency_key=f"{automation.id}:{external_event_id}", signature_status=signature_status, status="RUNNING", started_at=started, duration_ms=0, trigger=automation.trigger, nodes=nodes)
    session.add(run)
    await session.flush()
    try:
        await continue_automation(session, run, payload)
        run.status = "SUCCESS"
        AUTOMATION_RUNS.labels("success").inc()
    except Exception as exc:
        run.status = "FAILED"
        run.error = f"{type(exc).__name__}: {exc}"[:1000]
        automation.failures += 1
        AUTOMATION_RUNS.labels("failed").inc()
    run.finished_at = datetime.now(UTC)
    run.duration_ms = int((run.finished_at - started).total_seconds() * 1000)
    automation.executions += 1
    automation.last_run = run.finished_at.isoformat()
    automation.success_rate = round((automation.executions - automation.failures) * 100 / max(1, automation.executions), 2)
    return run


async def retry_automation_node(session: AsyncSession, run: AutomationRun, node: AutomationNodeRun) -> None:
    position = next(index for index, value in enumerate(run.nodes) if value.id == node.id)
    node.attempt += 1
    run.status = "RETRYING"
    try:
        await continue_automation(session, run, node.input, start_at=position)
        run.status = "SUCCESS"
        run.error = None
        run.finished_at = datetime.now(UTC)
    except Exception as exc:
        run.status = "FAILED"
        run.error = f"{type(exc).__name__}: {exc}"[:1000]
        raise


async def process_automation_event(session: AsyncSession, *, organization_id: str, event_type: str, external_event_id: str, payload: dict[str, object], request_id: str, correlation_id: str) -> list[AutomationRun]:
    automations = (await session.scalars(select(Automation).where(Automation.organization_id == organization_id, Automation.active.is_(True), Automation.trigger == event_type))).all()
    return [await execute_automation(session, automation, payload=payload, external_event_id=external_event_id, request_id=request_id, correlation_id=correlation_id) for automation in automations]
