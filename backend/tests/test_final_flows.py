import asyncio
from datetime import UTC, datetime

from sqlalchemy import select

from app.db.base import new_id
from app.db.session import SessionFactory
from app.models.entities import (
    Account,
    AIRequest,
    ApprovalRequest,
    AuditEvent,
    Automation,
    Call,
    Contact,
    KnowledgeChunk,
    KnowledgeDocument,
    Lead,
    Organization,
    Task,
    ToolProposal,
    User,
)
from app.rag.vector_store import DatabaseVectorStore
from app.services.automation_engine import execute_automation, retry_automation_node
from app.services.tool_proposals import register_tool_proposal


async def test_account_agent_persists_correlated_proposal_and_approval(client, manager_headers) -> None:  # type: ignore[no-untyped-def]
    response = await client.post("/api/v1/ai/accounts/1/analyze", headers=manager_headers)
    assert response.status_code == 200
    request_id = response.json()["requestId"]
    correlation_id = response.json()["correlationId"]
    async with SessionFactory() as session:
        ai_request = await session.scalar(select(AIRequest).where(AIRequest.request_id == request_id))
        proposal = await session.scalar(select(ToolProposal).where(ToolProposal.request_id == request_id))
        approval = await session.scalar(select(ApprovalRequest).where(ApprovalRequest.request_id == request_id))
        assert ai_request and proposal and approval
        assert proposal.policy_decision == "REQUIRE_APPROVAL"
        assert proposal.id == approval.tool_proposal_id
        assert {ai_request.correlation_id, proposal.correlation_id, approval.correlation_id} == {correlation_id}


async def test_real_sync_endpoint_returns_syncrun(client, manager_headers) -> None:  # type: ignore[no-untyped-def]
    response = await client.post("/api/v1/integrations/suitecrm/sync", headers=manager_headers)
    assert response.status_code == 200
    assert response.json()["id"]
    assert response.json()["status"] == "SUCCESS"
    assert response.json()["recordsFailed"] == 0


async def test_forbidden_tool_is_blocked_audited_and_never_approved() -> None:
    request_id = f"req-blocked-{new_id()}"
    async with SessionFactory() as session:
        result = await register_tool_proposal(session, organization_id="org-arcwell-demo", user_id="usr-1", user_name="Manager", role="MANAGER", request_id=request_id, correlation_id="corr-blocked", account_id="1", resource_type="Account", resource_id="1", resource_label="ACME", agent="Security test", tool_name="execute_sql", arguments={"query": "DELETE"}, current_value="safe", proposed_value="unsafe", reason="must be denied", evidence=[], confidence=1.0, risk_level="HIGH")
        await session.commit()
        approval = await session.scalar(select(ApprovalRequest).where(ApprovalRequest.request_id == request_id))
        audit = await session.scalar(select(AuditEvent).where(AuditEvent.request_id == request_id))
        assert result.proposal.status == "BLOCKED"
        assert approval is None
        assert audit and audit.status == "Blocked"


async def test_concurrent_approval_executes_once(client, manager_headers) -> None:  # type: ignore[no-untyped-def]
    async with SessionFactory() as session:
        approval = await session.get(ApprovalRequest, "apr-8")
        lead = await session.get(Lead, "8")
        assert approval and lead
        lead.status = "CONTACTED"
        approval.status = "PENDING"
        approval.current_value = "CONTACTED"
        approval.proposed_value = "QUALIFIED"
        approval.execution_status = "NOT_STARTED"
        await session.commit()
    responses = await asyncio.gather(client.post("/api/v1/approvals/apr-8/approve", headers=manager_headers), client.post("/api/v1/approvals/apr-8/approve", headers=manager_headers))
    assert sorted(response.status_code for response in responses) == [200, 409]
    async with SessionFactory() as session:
        audits = (await session.scalars(select(AuditEvent).where(AuditEvent.event == "AI_ACTION_APPROVED", AuditEvent.resource_id == "8"))).all()
        assert len(audits) == 1


async def test_full_automation_and_retry_continue_downstream(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    automation = Automation(id=new_id(), organization_id="org-arcwell-demo", name="Final flow", description="Test", trigger="lead.created", active=True, version="v1", owner_id="usr-1", owner_name="Manager", steps=["Validate Lead", "Deduplicate Lead", "Lead Score", "AI Classify", "Create Task", "Audit"], executions=0, source="test", success_rate=100, last_run="Never", avg_duration="0", failures=0)
    payload = {"email": "new.automation@example.test", "phone": "+1 555 9911", "account_id": "1", "lead_id": "1", "title": "Automation follow-up", "signals": ["budget_confirmed"], "engagement_score": 70, "semantic_score": 65}
    async with SessionFactory() as session:
        session.add(automation)
        run = await execute_automation(session, automation, payload=payload, external_event_id=new_id(), request_id="req-auto-final", correlation_id="corr-auto-final")
        await session.commit()
        assert run.status == "SUCCESS"
        assert all(node.status == "SUCCESS" for node in run.nodes)
        task = await session.scalar(select(Task).where(Task.title == "Automation follow-up"))
        audit = await session.scalar(select(AuditEvent).where(AuditEvent.correlation_id == "corr-auto-final"))
        assert task and audit

    attempts = 0
    async def flaky(session, run, node, current):  # type: ignore[no-untyped-def]
        nonlocal attempts
        del session, run, node, current
        attempts += 1
        if attempts == 1:
            raise OSError("external provider 429")
        return {"provider": "recovered"}
    from app.services import automation_engine
    monkeypatch.setitem(automation_engine.NODE_HANDLERS, "CRM_ACTION", flaky)
    retry_automation = Automation(id=new_id(), organization_id="org-arcwell-demo", name="Retry flow", description="Test", trigger="lead.created", active=True, version="v1", owner_id="usr-1", owner_name="Manager", steps=["CRM Action", "Audit"], executions=0, source="test", success_rate=100, last_run="Never", avg_duration="0", failures=0)
    async with SessionFactory() as session:
        session.add(retry_automation)
        run = await execute_automation(session, retry_automation, payload=payload, external_event_id=new_id(), request_id="req-retry", correlation_id="corr-retry")
        assert run.status == "FAILED" and run.nodes[1].status == "PENDING"
        await retry_automation_node(session, run, run.nodes[0])
        await session.commit()
        assert attempts == 2
        assert run.status == "SUCCESS"
        assert run.nodes[1].status == "SUCCESS"


async def test_cross_tenant_resources_are_invisible(client, manager_headers) -> None:  # type: ignore[no-untyped-def]
    suffix = new_id()
    org_id, user_id, account_id, contact_id, lead_id, approval_id, call_id, document_id = (f"{prefix}-{suffix}" for prefix in ("org-b", "user-b", "account-b", "contact-b", "lead-b", "approval-b", "call-b", "doc-b"))
    async with SessionFactory() as session:
        # The models declare no ORM relationships, so parents are flushed first.
        session.add(Organization(id=org_id, name="Tenant B", slug=f"tenant-b-{suffix}", status="ACTIVE"))
        await session.flush()
        session.add(User(id=user_id, organization_id=org_id, name="Tenant B Manager", email=f"manager-{suffix}@b.test", password_hash="unused", role="MANAGER", is_active=True))
        session.add(Account(id=account_id, organization_id=org_id, name="Private B", industry="Private", website="", location="", employees=1, status="Prospect", pipeline_value=0, score=0, last_activity="Never", description=""))
        await session.flush()
        session.add(Contact(id=contact_id, organization_id=org_id, account_id=account_id, first_name="Private", last_name="Contact", job_title="", email=f"contact-{suffix}@b.test", phone="", is_primary=True))
        session.add(Lead(id=lead_id, organization_id=org_id, account_id=account_id, first_name="Private", last_name="Lead", email=f"lead-{suffix}@b.test", phone="", job_title="", source="Test", status="CONTACTED", score=50, last_activity="Never", location=""))
        await session.flush()
        session.add(ApprovalRequest(id=approval_id, organization_id=org_id, resource_type="Lead", resource_id=lead_id, resource_label="Private Lead", action_type="Change status", requested_by="AI", current_value="CONTACTED", proposed_value="QUALIFIED", reason="private", confidence=0.9, tool_name="update_lead_proposal", tool_arguments={"lead_id": lead_id}, risk_level="MEDIUM", policy_checks=[], evidence=[], status="PENDING", request_id=f"req-{suffix}", correlation_id=f"corr-{suffix}", execution_status="NOT_STARTED"))
        session.add(Call(id=call_id, organization_id=org_id, account_id=account_id, contact_id=contact_id, sales_agent_id=user_id, occurred_at=datetime.now(UTC), duration_seconds=60, provider="test", sentiment="NEUTRAL", intent="LOW", disposition="NONE", follow_up_required=False, status="NEW", summary="", objections=[], quality={}, confidence=0, request_id=f"req-call-{suffix}", correlation_id=f"corr-call-{suffix}", proposed_actions=[]))
        session.add(KnowledgeDocument(id=document_id, organization_id=org_id, filename="tenant-b-secret.txt", mime_type="text/plain", size_bytes=6, status="Indexed", chunk_count=1, uploaded_by=user_id, uploader_name="B", access_level="Sales", storage_path="unused", checksum="b" * 64, content_text="secret"))
        await session.flush()
        session.add(KnowledgeChunk(id=new_id(), organization_id=org_id, document_id=document_id, filename="tenant-b-secret.txt", page=1, chunk_index=0, text="tenant b secret evidence", access_level="Sales", checksum="c" * 64))
        await session.commit()
    assert (await client.get(f"/api/v1/leads/{lead_id}", headers=manager_headers)).status_code == 404
    assert (await client.get(f"/api/v1/approvals/{approval_id}", headers=manager_headers)).status_code == 404
    assert (await client.post(f"/api/v1/approvals/{approval_id}/approve", headers=manager_headers)).status_code == 404
    assert (await client.get(f"/api/v1/calls/{call_id}", headers=manager_headers)).status_code == 404
    async with SessionFactory() as session:
        results = await DatabaseVectorStore().search(organization_id="org-arcwell-demo", role="MANAGER", query="tenant b secret", session=session)
        assert all(value.document != "tenant-b-secret.txt" for value in results)
