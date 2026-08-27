from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser
from app.core.exceptions import AppError, NotFoundError
from app.db.base import new_id
from app.db.session import get_session
from app.models.entities import ApprovalRequest, AuditEvent, OutboxEvent, ToolProposal
from app.schemas.common import RejectInput
from app.services.crm_application import CRMApplicationService
from app.services.policy import PolicyDecision, evaluate_policy
from app.services.rbac import require_permission

router = APIRouter(tags=["Approvals"])
Session = Annotated[AsyncSession, Depends(get_session)]


def approval_json(item: ApprovalRequest) -> dict[str, object]:
    return {"id": item.id, "actionType": item.action_type, "resource": item.resource_label, "requestedBy": item.requested_by, "requestedAt": item.requested_at.isoformat(), "currentValue": item.current_value, "proposedValue": item.proposed_value, "reason": item.reason, "confidence": round(item.confidence * 100) if item.confidence <= 1 else round(item.confidence), "status": item.status, "tool": item.tool_name, "agent": item.requested_by, "riskLevel": item.risk_level, "requestId": item.request_id, "correlationId": item.correlation_id, "policyChecks": item.policy_checks, "evidence": item.evidence, "toolArguments": item.tool_arguments, "rejectionReason": item.rejection_reason}


async def approval_for_tenant(session: AsyncSession, user: CurrentUser, approval_id: str, lock: bool = False) -> ApprovalRequest:
    query = select(ApprovalRequest).where(ApprovalRequest.id == approval_id, ApprovalRequest.organization_id == user.organization_id)
    if lock:
        query = query.with_for_update()
    item = await session.scalar(query)
    if item is None:
        raise NotFoundError("APPROVAL_NOT_FOUND", "Approval request not found")
    return item


@router.get("/approvals")
async def approvals(session: Session, user: Annotated[CurrentUser, Depends(require_permission("approval.read"))], status: str | None = None) -> list[dict[str, object]]:
    query = select(ApprovalRequest).where(ApprovalRequest.organization_id == user.organization_id)
    if status:
        query = query.where(ApprovalRequest.status == status)
    return [approval_json(item) for item in (await session.scalars(query.order_by(ApprovalRequest.requested_at.desc()))).all()]


@router.get("/approvals/{approval_id}")
async def approval_detail(approval_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("approval.read"))]) -> dict[str, object]:
    return approval_json(await approval_for_tenant(session, user, approval_id))


@router.post("/approvals/{approval_id}/approve")
async def approve(approval_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("approval.approve"))]) -> dict[str, object]:
    item = await approval_for_tenant(session, user, approval_id, lock=True)
    if item.status != "PENDING":
        raise AppError("APPROVAL_ALREADY_RESOLVED", "Approval is no longer pending", 409)
    claim = await session.execute(
        update(ApprovalRequest)
        .where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.organization_id == user.organization_id,
            ApprovalRequest.status == "PENDING",
            ApprovalRequest.execution_status == "NOT_STARTED",
        )
        .values(execution_status="EXECUTING")
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise AppError("APPROVAL_ALREADY_EXECUTING", "Approval execution has already been claimed", 409)
    item.execution_status = "EXECUTING"
    result = evaluate_policy(role=user.role, tool=item.tool_name, resource_organization_id=item.organization_id, actor_organization_id=user.organization_id)
    if result.decision == PolicyDecision.DENY:
        raise AppError("POLICY_DENIED", result.reason, 403)
    before: dict[str, object] = {"value": item.current_value}
    after: dict[str, object] = {"value": item.proposed_value}
    crm = CRMApplicationService(session, user.organization_id, item.request_id, item.correlation_id)
    if item.tool_name == "update_lead_proposal":
        execution = await crm.update_lead_status(item.resource_id, item.current_value, item.proposed_value)
    elif item.tool_name == "update_opportunity_proposal":
        execution = await crm.update_opportunity_stage(item.resource_id, item.current_value, item.proposed_value)
    elif item.tool_name == "create_task_proposal":
        execution = await crm.create_task_for_lead(lead_id=item.resource_id, title=item.proposed_value, due_date=date.today() + timedelta(days=1))
    else:
        raise AppError("UNSUPPORTED_APPROVAL_TOOL", "This approved tool cannot be executed", 422)
    item.status = "APPROVED"
    item.approved_by = user.id
    item.resolved_at = datetime.now(UTC)
    item.execution_status = "EXECUTED"
    if execution.simulated:
        item.execution_status = "SIMULATED"
    if item.tool_proposal_id:
        proposal = await session.scalar(select(ToolProposal).where(ToolProposal.id == item.tool_proposal_id, ToolProposal.organization_id == user.organization_id).with_for_update())
        if proposal is not None:
            proposal.status = item.execution_status
    audit = AuditEvent(id=new_id(), organization_id=user.organization_id, actor_user_id=user.id, actor_name=user.name, event="AI_ACTION_APPROVED", resource_type=item.resource_type, resource_id=item.resource_id, resource_label=item.resource_label, action=item.action_type, before=before, after=after, request_id=item.request_id, correlation_id=item.correlation_id, status="Success", metadata_json={"approvalId": item.id, "policy": result.reason, "execution": execution.model_dump(mode="json")})
    outbox = OutboxEvent(id=new_id(), organization_id=user.organization_id, event_type="approval.executed", aggregate_type=item.resource_type, aggregate_id=item.resource_id, payload={"approvalId": item.id, "requestId": item.request_id, "correlationId": item.correlation_id}, status="PENDING")
    session.add_all([audit, outbox])
    await session.commit()
    return approval_json(item)


@router.post("/approvals/{approval_id}/reject")
async def reject(approval_id: str, payload: RejectInput, session: Session, user: Annotated[CurrentUser, Depends(require_permission("approval.approve"))]) -> dict[str, object]:
    item = await approval_for_tenant(session, user, approval_id, lock=True)
    if item.status != "PENDING":
        raise AppError("APPROVAL_ALREADY_RESOLVED", "Approval is no longer pending", 409)
    item.status = "REJECTED"
    item.rejection_reason = payload.reason
    item.approved_by = user.id
    item.resolved_at = datetime.now(UTC)
    item.execution_status = "NOT_STARTED"
    session.add(AuditEvent(id=new_id(), organization_id=user.organization_id, actor_user_id=user.id, actor_name=user.name, event="AI_ACTION_REJECTED", resource_type=item.resource_type, resource_id=item.resource_id, resource_label=item.resource_label, action=item.action_type, before={"status": "PENDING"}, after={"status": "REJECTED", "reason": payload.reason}, request_id=item.request_id, correlation_id=item.correlation_id, status="Success", metadata_json={"approvalId": item.id}))
    await session.commit()
    return approval_json(item)
