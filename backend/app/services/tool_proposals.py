from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import new_id
from app.models.entities import ApprovalRequest, AuditEvent, ToolProposal
from app.services.policy import PolicyDecision, PolicyResult, evaluate_policy


@dataclass(frozen=True)
class ProposalResult:
    proposal: ToolProposal
    policy: PolicyResult
    approval: ApprovalRequest | None


async def register_tool_proposal(
    session: AsyncSession, *, organization_id: str, user_id: str, user_name: str,
    role: str, request_id: str, correlation_id: str, account_id: str | None,
    resource_type: str, resource_id: str, resource_label: str, agent: str,
    tool_name: str, arguments: dict[str, object], current_value: str,
    proposed_value: str, reason: str, evidence: list[str], confidence: float,
    risk_level: str = "MEDIUM",
) -> ProposalResult:
    policy = evaluate_policy(
        role=role, tool=tool_name, resource_organization_id=organization_id,
        actor_organization_id=organization_id,
        arguments_valid=bool(resource_id and proposed_value and arguments),
    )
    proposal = ToolProposal(
        id=new_id(), organization_id=organization_id, account_id=account_id, user_id=user_id,
        resource_type=resource_type, resource_id=resource_id, request_id=request_id,
        correlation_id=correlation_id, agent=agent, tool_name=tool_name, arguments=arguments,
        risk_level=risk_level, reason=reason, confidence=confidence,
        policy_decision=policy.decision.value,
        status="BLOCKED" if policy.decision == PolicyDecision.DENY else "PROPOSED",
    )
    session.add(proposal)
    # ApprovalRequest references the proposal by id, but the models deliberately
    # do not expose an ORM relationship. Persist the parent first so PostgreSQL
    # can enforce the foreign key deterministically within the transaction.
    await session.flush([proposal])
    approval: ApprovalRequest | None = None
    if policy.decision == PolicyDecision.REQUIRE_APPROVAL:
        approval = ApprovalRequest(
            id=new_id(), organization_id=organization_id, tool_proposal_id=proposal.id,
            resource_type=resource_type, resource_id=resource_id, resource_label=resource_label,
            action_type=tool_name, requested_by=agent, current_value=current_value,
            proposed_value=proposed_value, reason=reason, confidence=confidence,
            tool_name=tool_name, tool_arguments=arguments, risk_level=risk_level,
            policy_checks=policy.checks, evidence=evidence, status="PENDING",
            request_id=request_id, correlation_id=correlation_id, execution_status="NOT_STARTED",
        )
        proposal.status = "AWAITING_APPROVAL"
        session.add(approval)
    session.add(AuditEvent(
        id=new_id(), organization_id=organization_id, actor_user_id=user_id, actor_name=user_name,
        event="TOOL_PROPOSAL_EVALUATED", resource_type=resource_type, resource_id=resource_id,
        resource_label=resource_label, action=tool_name, before=None,
        after={"decision": policy.decision.value, "proposalId": proposal.id},
        request_id=request_id, correlation_id=correlation_id,
        status="Blocked" if policy.decision == PolicyDecision.DENY else "Success",
        metadata_json={"checks": policy.checks, "arguments": arguments},
    ))
    await session.flush()
    return ProposalResult(proposal, policy, approval)
