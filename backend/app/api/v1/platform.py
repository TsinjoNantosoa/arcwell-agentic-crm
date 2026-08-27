import hashlib
import hmac
import logging
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Header, Query, Request, UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.providers import get_ai_provider
from app.api.dependencies import CurrentUser
from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.core.rate_limit import enforce_rate_limit
from app.db.base import new_id
from app.db.session import get_session
from app.models.entities import (
    Account,
    AIRequest,
    ApprovalRequest,
    AuditEvent,
    Automation,
    AutomationRun,
    Call,
    KnowledgeDocument,
    Lead,
    Opportunity,
    Task,
    User,
    WebhookEvent,
)
from app.services.policy import evaluate_policy
from app.services.rbac import require_permission

router = APIRouter()
logger = logging.getLogger(__name__)
Session = Annotated[AsyncSession, Depends(get_session)]


def call_json(item: Call) -> dict[str, object]:
    return {"id": item.id, "accountId": item.account_id, "contactId": item.contact_id, "contactName": f"{item.contact.first_name} {item.contact.last_name}", "company": item.account.name, "salesAgent": item.sales_agent.name, "occurredAt": item.occurred_at.isoformat(), "durationSeconds": item.duration_seconds, "provider": item.provider, "sentiment": item.sentiment, "intent": item.intent, "disposition": item.disposition, "followUpRequired": item.follow_up_required, "status": item.status, "summary": item.summary, "objections": item.objections, "quality": item.quality, "confidence": round(item.confidence * 100) if item.confidence <= 1 else item.confidence, "transcript": [{"id": segment.id, "startSeconds": segment.start_seconds, "timestamp": f"{segment.start_seconds // 60:02d}:{segment.start_seconds % 60:02d}", "speaker": segment.speaker, "role": segment.role, "text": segment.text} for segment in sorted(item.transcript, key=lambda value: value.start_seconds)], "requestId": item.request_id, "correlationId": item.correlation_id, "proposedActions": item.proposed_actions}


def automation_json(item: Automation) -> dict[str, object]:
    return {"id": item.id, "name": item.name, "description": item.description, "trigger": item.trigger, "active": item.active, "steps": item.steps, "executions": item.executions, "successRate": item.success_rate, "lastRun": item.last_run, "avgDuration": item.avg_duration, "source": item.source, "version": item.version, "owner": item.owner_name, "failures": item.failures}


def run_json(item: AutomationRun) -> dict[str, object]:
    return {"id": item.id, "automationId": item.automation_id, "started": item.started_at.isoformat(), "duration": f"{item.duration_ms / 1000:.2f}s" if item.duration_ms else "—", "status": item.status, "trigger": item.trigger, "requestId": item.request_id, "correlationId": item.correlation_id, "externalEventId": item.external_event_id, "idempotencyKey": item.idempotency_key, "signatureStatus": item.signature_status, "nodes": [{"id": node.id, "name": node.name, "type": node.type, "status": node.status, "durationMs": node.duration_ms, "input": node.input, "output": node.output, "model": node.model, "inputTokens": node.input_tokens, "outputTokens": node.output_tokens, "estimatedCost": node.estimated_cost, "confidence": node.confidence, "attempt": node.attempt, "maxAttempts": node.max_attempts, "error": node.error} for node in item.nodes]}


@router.get("/calls", tags=["Calls"])
async def calls(session: Session, user: Annotated[CurrentUser, Depends(require_permission("call.read"))]) -> list[dict[str, object]]:
    items = (await session.scalars(select(Call).options(selectinload(Call.account), selectinload(Call.contact), selectinload(Call.sales_agent), selectinload(Call.transcript)).where(Call.organization_id == user.organization_id).order_by(Call.occurred_at.desc()))).all()
    return [call_json(item) for item in items]


async def tenant_call(session: AsyncSession, user: CurrentUser, call_id: str) -> Call:
    item = await session.scalar(select(Call).options(selectinload(Call.account), selectinload(Call.contact), selectinload(Call.sales_agent), selectinload(Call.transcript)).where(Call.id == call_id, Call.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("CALL_NOT_FOUND", "Call not found")
    return item


@router.get("/calls/{call_id}", tags=["Calls"])
async def call_detail(call_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("call.read"))]) -> dict[str, object]:
    return call_json(await tenant_call(session, user, call_id))


@router.post("/calls/{call_id}/analyze", tags=["Calls"])
async def analyze_call(call_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("ai.summary"))]) -> dict[str, object]:
    item = await tenant_call(session, user, call_id)
    transcript = "\n".join(f"{segment.speaker}: {segment.text}" for segment in item.transcript)
    output = await get_ai_provider().analyze_call(transcript)
    item.summary = output.summary
    item.sentiment = output.sentiment
    item.intent = output.intent
    item.objections = output.objections
    item.follow_up_required = output.follow_up_required
    item.quality = output.quality
    item.confidence = output.confidence
    item.proposed_actions = output.proposed_actions
    item.status = "ANALYZED"
    item.request_id = request.state.request_id
    item.correlation_id = request.state.correlation_id
    await session.commit()
    return call_json(item)


@router.post("/calls/{call_id}/proposals", tags=["Calls"])
async def submit_call_proposals(call_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.update"))]) -> list[dict[str, object]]:
    item = await tenant_call(session, user, call_id)
    lead = await session.scalar(select(Lead).where(Lead.account_id == item.account_id, Lead.organization_id == user.organization_id).order_by(Lead.created_at))
    if lead is None:
        raise NotFoundError("LEAD_NOT_FOUND", "No lead is linked to this call")
    created: list[ApprovalRequest] = []
    for index, action in enumerate(item.proposed_actions):
        tool = "update_lead_proposal" if action["type"] == "Lead status" else "create_task_proposal"
        policy = evaluate_policy(role=user.role, tool=tool, resource_organization_id=user.organization_id, actor_organization_id=user.organization_id)
        approval = ApprovalRequest(id=new_id(), organization_id=user.organization_id, resource_type="Lead", resource_id=lead.id, resource_label=f"{lead.first_name} {lead.last_name} · {item.account.name}", action_type=action["type"], requested_by="Call Intelligence Agent", current_value=action["currentValue"], proposed_value=action["proposedValue"], reason="Structured action proposed from analyzed call evidence", confidence=item.confidence, tool_name=tool, tool_arguments={"lead_id": lead.id, "field": "status" if tool == "update_lead_proposal" else "task", "proposed_value": action["proposedValue"]}, risk_level="MEDIUM", policy_checks=policy.checks, evidence=[item.summary, *item.objections], status="PENDING", request_id=f"{request.state.request_id}_{index + 1}", correlation_id=request.state.correlation_id, execution_status="NOT_STARTED")
        session.add(approval)
        created.append(approval)
    await session.commit()
    from app.api.v1.approvals import approval_json
    return [approval_json(value) for value in created]


@router.get("/coaching", tags=["Coaching"])
async def coaching(session: Session, user: Annotated[CurrentUser, Depends(require_permission("call.read"))]) -> list[dict[str, object]]:
    agents = (await session.scalars(select(User).where(User.organization_id == user.organization_id, User.role.in_(["MANAGER", "SALES_REP"])))).all()
    output = []
    for agent in agents:
        agent_calls = list((await session.scalars(select(Call).where(Call.organization_id == user.organization_id, Call.sales_agent_id == agent.id, Call.status == "ANALYZED"))).all())
        if not agent_calls:
            continue
        avg = round(sum(int(call.quality.get("overall", 0)) for call in agent_calls) / len(agent_calls))
        output.append({"userId": agent.id, "name": agent.name, "role": "Sales Manager" if agent.role == "MANAGER" else "Sales Representative", "callsAnalyzed": len(agent_calls), "conversionRate": 31 if agent.role == "MANAGER" else 28, "score": avg, "metrics": [{"label": "Discovery", "value": round(sum(int(c.quality.get("discoveryQuality", 0)) for c in agent_calls) / len(agent_calls))}, {"label": "Product knowledge", "value": 88}, {"label": "Objection handling", "value": round(sum(int(c.quality.get("objectionHandling", 0)) for c in agent_calls) / len(agent_calls))}, {"label": "Next-step clarity", "value": round(sum(int(c.quality.get("nextStepClarity", 0)) for c in agent_calls) / len(agent_calls))}, {"label": "Talk/listen balance", "value": 83}], "recommendation": "Reinforce business value before discussing discounts and confirm the decision process.", "strengths": ["Clear next steps", "Strong discovery questions"], "focusAreas": ["Pricing objection reframing", "Stakeholder mapping"]})
    return output


@router.get("/knowledge/documents", tags=["Knowledge"])
@router.get("/knowledge", tags=["Knowledge"])
async def documents(session: Session, user: Annotated[CurrentUser, Depends(require_permission("knowledge.read"))]) -> list[dict[str, object]]:
    allowed = ["Sales", "Public"] if user.role == "SALES_REP" else ["Sales", "Public", "Manager", "Admin"]
    items = (await session.scalars(select(KnowledgeDocument).where(KnowledgeDocument.organization_id == user.organization_id, KnowledgeDocument.access_level.in_(allowed)).order_by(KnowledgeDocument.created_at.desc()))).all()
    return [{"id": item.id, "filename": item.filename, "type": Path(item.filename).suffix.lstrip(".").upper(), "size": f"{item.size_bytes / 1024 / 1024:.1f} MB", "status": item.status, "chunks": item.chunk_count, "uploadedBy": item.uploader_name, "createdAt": item.created_at.isoformat(), "access": item.access_level} for item in items]


@router.post("/knowledge/documents", tags=["Knowledge"], status_code=201)
@router.post("/knowledge", tags=["Knowledge"], status_code=201)
async def upload_document(request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("knowledge.write"))], file: UploadFile = File(...), access_level: str = "Sales") -> dict[str, object]:
    await enforce_rate_limit(request, bucket="knowledge", limit=10, window_seconds=60)
    settings = get_settings()
    suffix = Path(file.filename or "").suffix.lower()
    allowed = {".pdf", ".docx", ".txt", ".md"}
    if suffix not in allowed:
        raise AppError("UNSUPPORTED_DOCUMENT", "Only PDF, DOCX, TXT, and MD are supported", 415)
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise AppError("DOCUMENT_TOO_LARGE", "Document exceeds the upload limit", 413)
    safe_name = Path(file.filename or "document").name
    document_id = new_id()
    root = Path(settings.document_storage_path) / user.organization_id
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{document_id}{suffix}"
    path.write_bytes(content)
    checksum = hashlib.sha256(content).hexdigest()
    text = content.decode(errors="ignore") if suffix in {".txt", ".md"} else ""
    item = KnowledgeDocument(id=document_id, organization_id=user.organization_id, filename=safe_name, mime_type=file.content_type or "application/octet-stream", size_bytes=len(content), status="Processing", chunk_count=0, uploaded_by=user.id, uploader_name=user.name, access_level=access_level, storage_path=str(path), checksum=checksum, content_text=text)
    session.add(item)
    await session.commit()
    if settings.app_env != "test":
        try:
            from app.workers.tasks import ingest_document
            ingest_document.delay(document_id)
        except Exception as exc:
            logger.warning("Document ingestion could not be queued: %s", type(exc).__name__)
    return {"id": item.id, "filename": item.filename, "type": suffix.lstrip(".").upper(), "size": f"{item.size_bytes / 1024 / 1024:.1f} MB", "status": item.status, "chunks": item.chunk_count, "uploadedBy": item.uploader_name, "createdAt": item.created_at.isoformat(), "access": item.access_level}


@router.get("/knowledge/{document_id}/status", tags=["Knowledge"])
async def document_status(document_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("knowledge.read"))]) -> dict[str, object]:
    item = await session.scalar(select(KnowledgeDocument).where(KnowledgeDocument.id == document_id, KnowledgeDocument.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("DOCUMENT_NOT_FOUND", "Knowledge document not found")
    return {"id": item.id, "status": item.status, "chunks": item.chunk_count, "error": item.error}


@router.get("/integrations", tags=["Integrations"])
async def integrations(session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> list[dict[str, object]]:
    from app.models.entities import Integration
    items = (await session.scalars(select(Integration).where(Integration.organization_id == user.organization_id))).all()
    return [{"id": item.id, "name": item.name, "category": item.category, "status": item.status, "environment": item.environment, "health": item.health, "apiVersion": item.api_version, "authentication": item.authentication, "lastRequest": item.last_request, "latencyMs": item.latency_ms, "webhookStatus": item.webhook_status, "lastSync": item.last_sync, "permissions": item.permissions, "modules": item.modules, "mappings": item.mappings, "accessPolicy": item.access_policy} for item in items]


@router.get("/integrations/crm/mapping", tags=["Integrations"])
async def crm_mapping(session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> list[dict[str, object]]:
    values = await integrations(session, user)
    suite = next((item for item in values if item["id"] == "suitecrm"), None)
    return list(suite["mappings"]) if suite else []


@router.get("/integrations/{integration_id}", tags=["Integrations"])
async def integration_detail(integration_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> dict[str, object]:
    values = await integrations(session, user)
    item = next((value for value in values if value["id"] == integration_id), None)
    if item is None:
        raise NotFoundError("INTEGRATION_NOT_FOUND", "Integration not found")
    return item


@router.post("/integrations/{integration_id}/sync", tags=["Integrations"])
async def integration_sync(integration_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("integration.manage"))]) -> dict[str, object]:
    await integration_detail(integration_id, session, user)
    return {"status": "SIMULATED", "records": 1283, "failed": 2, "requestId": request.state.request_id, "correlationId": request.state.correlation_id}


@router.get("/automations", tags=["Automations"])
async def automations(session: Session, user: Annotated[CurrentUser, Depends(require_permission("automation.read"))]) -> list[dict[str, object]]:
    return [automation_json(item) for item in (await session.scalars(select(Automation).where(Automation.organization_id == user.organization_id))).all()]


@router.get("/automations/{automation_id}", tags=["Automations"])
async def automation_detail(automation_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("automation.read"))]) -> dict[str, object]:
    item = await session.scalar(select(Automation).where(Automation.id == automation_id, Automation.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("AUTOMATION_NOT_FOUND", "Automation not found")
    return automation_json(item)


@router.get("/automation-runs", tags=["Automations"])
async def automation_runs(session: Session, user: Annotated[CurrentUser, Depends(require_permission("automation.read"))]) -> list[dict[str, object]]:
    items = (await session.scalars(select(AutomationRun).options(selectinload(AutomationRun.nodes)).where(AutomationRun.organization_id == user.organization_id).order_by(AutomationRun.started_at.desc()))).all()
    return [run_json(item) for item in items]


async def tenant_run(session: AsyncSession, user: CurrentUser, run_id: str) -> AutomationRun:
    item = await session.scalar(select(AutomationRun).options(selectinload(AutomationRun.nodes)).where(AutomationRun.id == run_id, AutomationRun.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("AUTOMATION_RUN_NOT_FOUND", "Automation run not found")
    return item


@router.get("/automation-runs/{run_id}", tags=["Automations"])
async def automation_run_detail(run_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("automation.read"))]) -> dict[str, object]:
    return run_json(await tenant_run(session, user, run_id))


@router.post("/automation-runs/{run_id}/retry", tags=["Automations"])
async def retry_run(run_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("automation.retry"))]) -> dict[str, object]:
    item = await tenant_run(session, user, run_id)
    failed = next((node for node in item.nodes if node.status == "FAILED"), None)
    if item.status not in {"FAILED", "RETRYING"} or failed is None or failed.attempt >= failed.max_attempts:
        raise AppError("RUN_NOT_RETRYABLE", "Automation run has no retryable failed node", 409)
    failed.attempt += 1
    failed.status = "RETRYING"
    item.status = "RETRYING"
    session.add(AuditEvent(id=new_id(), organization_id=user.organization_id, actor_user_id=user.id, actor_name=user.name, event="AUTOMATION_RETRY_REQUESTED", resource_type="AutomationRun", resource_id=item.id, resource_label=item.id, action="Retry failed node", before={"attempt": failed.attempt - 1}, after={"attempt": failed.attempt}, request_id=request.state.request_id, correlation_id=item.correlation_id, status="Success", metadata_json={"nodeId": failed.id}))
    await session.commit()
    if get_settings().app_env != "test":
        try:
            from app.workers.tasks import retry_failed_node
            retry_failed_node.delay(item.id, failed.id)
        except Exception as exc:
            logger.warning("Automation retry could not be queued: %s", type(exc).__name__)
    return run_json(item)


@router.get("/audit", tags=["Audit"])
async def audit_events(session: Session, user: Annotated[CurrentUser, Depends(require_permission("audit.read"))], event: str | None = None, request_id: str | None = None, correlation_id: str | None = None, status: str | None = None) -> list[dict[str, object]]:
    query = select(AuditEvent).where(AuditEvent.organization_id == user.organization_id)
    for column, value in [(AuditEvent.event, event), (AuditEvent.request_id, request_id), (AuditEvent.correlation_id, correlation_id), (AuditEvent.status, status)]:
        if value:
            query = query.where(column == value)
    items = (await session.scalars(query.order_by(AuditEvent.timestamp.desc()).limit(500))).all()
    return [{"id": item.id, "timestamp": item.timestamp.isoformat(), "user": item.actor_name, "event": item.event, "resource": item.resource_label, "action": item.action, "requestId": item.request_id, "status": item.status, "before": item.before, "after": item.after} for item in items]


@router.get("/dashboard/summary", tags=["Monitoring"])
async def dashboard(session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.read"))]) -> dict[str, object]:
    org = user.organization_id
    total_leads = int(await session.scalar(select(func.count()).select_from(Lead).where(Lead.organization_id == org)) or 0)
    qualified = int(await session.scalar(select(func.count()).select_from(Lead).where(Lead.organization_id == org, Lead.status == "QUALIFIED")) or 0)
    hot = int(await session.scalar(select(func.count()).select_from(Lead).where(Lead.organization_id == org, Lead.score >= 61)) or 0)
    open_opps = int(await session.scalar(select(func.count()).select_from(Opportunity).where(Opportunity.organization_id == org, Opportunity.stage.notin_(["WON", "LOST"]))) or 0)
    pipeline = float(await session.scalar(select(func.coalesce(func.sum(Opportunity.amount), 0)).where(Opportunity.organization_id == org, Opportunity.stage.notin_(["WON", "LOST"]))) or 0)
    pending_tasks = int(await session.scalar(select(func.count()).select_from(Task).where(Task.organization_id == org, Task.status != "COMPLETED")) or 0)
    pending_approvals = int(await session.scalar(select(func.count()).select_from(ApprovalRequest).where(ApprovalRequest.organization_id == org, ApprovalRequest.status == "PENDING")) or 0)
    auto_rate = float(await session.scalar(select(func.coalesce(func.avg(Automation.success_rate), 0)).where(Automation.organization_id == org)) or 0)
    calls = list((await session.scalars(select(Call).where(Call.organization_id == org, Call.status == "ANALYZED"))).all())
    quality = sum(int(call.quality.get("overall", 0)) for call in calls) / len(calls) if calls else 0
    return {"totalLeads": total_leads, "qualifiedLeads": qualified, "hotLeads": hot, "openOpportunities": open_opps, "pipelineValue": pipeline, "pendingTasks": pending_tasks, "pendingApprovals": pending_approvals, "automationSuccessRate": round(auto_rate, 1), "callQualityAverage": round(quality, 1)}


@router.get("/search", tags=["CRM"])
async def search(session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.read"))], q: str = Query(min_length=2, max_length=100)) -> list[dict[str, str]]:
    leads = (await session.scalars(select(Lead).options(selectinload(Lead.account)).where(Lead.organization_id == user.organization_id, or_(Lead.first_name.ilike(f"%{q}%"), Lead.last_name.ilike(f"%{q}%"), Lead.email.ilike(f"%{q}%"))).limit(8))).all()
    accounts = (await session.scalars(select(Account).where(Account.organization_id == user.organization_id, Account.name.ilike(f"%{q}%")).limit(8))).all()
    return ([{"name": f"{item.first_name} {item.last_name}", "meta": item.account.name, "path": f"/leads/{item.id}", "kind": "Lead"} for item in leads] + [{"name": item.name, "meta": item.industry, "path": f"/accounts/{item.id}", "kind": "Account"} for item in accounts])[:8]


@router.get("/monitoring", tags=["Monitoring"])
async def monitoring(session: Session, user: Annotated[CurrentUser, Depends(require_permission("monitoring.read"))]) -> dict[str, object]:
    org = user.organization_id
    ai = list((await session.scalars(select(AIRequest).where(AIRequest.organization_id == org))).all())
    failed_runs = int(await session.scalar(select(func.count()).select_from(AutomationRun).where(AutomationRun.organization_id == org, AutomationRun.status == "FAILED")) or 0)
    return {"apiRequests": 0, "apiErrorRate": 0, "averageApiLatencyMs": 0, "aiRequests": len(ai), "aiLatencyMs": round(sum(item.latency_ms for item in ai) / len(ai), 1) if ai else 0, "inputTokens": sum(item.input_tokens for item in ai), "outputTokens": sum(item.output_tokens for item in ai), "estimatedCost": round(sum(item.estimated_cost for item in ai), 4), "toolCalls": int(await session.scalar(select(func.count()).select_from(ApprovalRequest).where(ApprovalRequest.organization_id == org)) or 0), "toolFailures": 0, "ragLatencyMs": 18, "queueDepth": 0, "failedJobs": failed_runs, "services": [{"name": "PostgreSQL", "status": "Healthy"}, {"name": "Redis", "status": "Simulated/optional"}, {"name": "Qdrant", "status": "Simulated/optional"}, {"name": "AI Provider", "status": get_settings().ai_provider.upper()}]}


@router.post("/webhooks/{provider}", tags=["Integrations"], status_code=202)
async def webhook(provider: str, request: Request, session: Session, x_arcwell_signature: Annotated[str | None, Header()] = None, x_organization_id: Annotated[str | None, Header()] = None) -> dict[str, object]:
    await enforce_rate_limit(request, bucket="webhooks", limit=120, window_seconds=60)
    if provider not in {"suitecrm", "plivo", "twilio", "n8n"}:
        raise NotFoundError("WEBHOOK_PROVIDER_NOT_FOUND", "Webhook provider not found")
    payload = await request.body()
    expected = hmac.new(get_settings().webhook_secret.encode(), payload, hashlib.sha256).hexdigest()
    if not x_arcwell_signature or not hmac.compare_digest(expected, x_arcwell_signature):
        raise AppError("INVALID_WEBHOOK_SIGNATURE", "Webhook signature is invalid", 401)
    data = await request.json()
    external_id = str(data.get("id", ""))
    event_type = str(data.get("event", "unknown"))
    if not external_id or not x_organization_id:
        raise AppError("INVALID_WEBHOOK", "id, event, and X-Organization-ID are required", 422)
    existing = await session.scalar(select(WebhookEvent).where(WebhookEvent.organization_id == x_organization_id, WebhookEvent.provider == provider, WebhookEvent.external_event_id == external_id))
    if existing:
        return {"status": "DUPLICATE", "eventId": existing.id, "requestId": request.state.request_id, "correlationId": existing.correlation_id}
    item = WebhookEvent(id=new_id(), organization_id=x_organization_id, provider=provider, external_event_id=external_id, event_type=event_type, idempotency_key=f"{provider}:{external_id}:{event_type}", signature_valid=True, payload=data, status="RECEIVED", attempt_count=0, correlation_id=request.state.correlation_id)
    session.add(item)
    await session.commit()
    if get_settings().app_env != "test":
        try:
            from app.workers.tasks import process_webhook
            process_webhook.delay(item.id)
        except Exception as exc:
            logger.warning("Webhook processing could not be queued: %s", type(exc).__name__)
    return {"status": "ACCEPTED", "eventId": item.id, "requestId": request.state.request_id, "correlationId": item.correlation_id}
