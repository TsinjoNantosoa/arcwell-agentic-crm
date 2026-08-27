import asyncio
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionFactory
from app.models.entities import (
    Account,
    AccountIntelligence,
    Activity,
    ApprovalRequest,
    AuditEvent,
    Automation,
    AutomationNodeRun,
    AutomationRun,
    Call,
    CallTranscriptSegment,
    Contact,
    Integration,
    KnowledgeDocument,
    Lead,
    LeadScoreSnapshot,
    Opportunity,
    Organization,
    Task,
    User,
)
from app.services.policy import evaluate_policy

ORG_ID = "org-arcwell-demo"


async def seed() -> None:
    async with SessionFactory() as session:
        if await session.scalar(select(Organization).where(Organization.id == ORG_ID)):
            print("Arcwell demo data already exists")
            return
        now = datetime.now(UTC)
        organization = Organization(id=ORG_ID, name="Arcwell Demo", slug="arcwell-demo", status="ACTIVE")
        users = [
            User(id="usr-admin", organization_id=ORG_ID, name="Amelia Stone", email="admin@arcwell.demo", password_hash=hash_password("demo123"), role="ADMIN", is_active=True),
            User(id="usr-1", organization_id=ORG_ID, name="Sarah Jones", email="manager@arcwell.demo", password_hash=hash_password("demo123"), role="MANAGER", is_active=True),
            User(id="usr-2", organization_id=ORG_ID, name="Alex Morgan", email="sales@arcwell.demo", password_hash=hash_password("demo123"), role="SALES_REP", is_active=True),
        ]
        names = ["ACME Corporation", "Northstar Labs", "VantaWorks", "Kora Systems", "Altitude Cloud", "Lumen Finance", "Nimbus Health", "Cedar & Co", "Vertex Logistics", "Aurora Retail", "Mada Digital", "Brightpath AI"]
        accounts = [Account(id=str(i + 1), organization_id=ORG_ID, name=name, industry=["Enterprise Software", "Biotechnology", "Logistics", "Financial Services"][i % 4], website=f"{name.lower().replace(' ', '')}.example", location=["Antananarivo, Madagascar", "New York, US", "Paris, France"][i % 3], employees=120 + i * 67, status="Prospect" if i % 4 else "Customer", owner_id="usr-1" if i % 2 == 0 else "usr-2", pipeline_value=185000 + i * 12000, score=84 - i % 12, last_activity=f"{i + 1} hours ago", description=f"{name} is evaluating governed AI-enabled revenue operations.") for i, name in enumerate(names)]
        first_names = ["John", "Maya", "Owen", "Aisha", "Leo", "Sofia", "Daniel", "Nora", "Ethan", "Priya", "Marc", "Emma", "Lucas", "Amelia", "Noah", "Ines", "Adam", "Chloe", "Sam", "Lina", "Theo", "Zara", "Ben", "Ana", "Hugo", "Grace", "Idris", "Clara", "Kenji", "Fatima", "Jonas", "Maeve", "Ravi", "Tara", "Louis", "Amina", "Felix", "Ivy", "Paul", "Leila", "Tom", "Aya", "Moussa", "Elise", "Victor", "Nadia", "Peter", "Lara", "Karim", "Rose"]
        last_names = ["Smith", "Patel", "Brooks", "Diallo", "Martin", "Reyes", "Kim", "Bennett", "Williams", "Shah", "Rakoto", "Wilson", "Chen", "Davis", "Taylor", "Bernard", "Okafor", "Dubois", "Miller", "Hassan", "Anderson", "Ali", "Clark", "Silva", "Ravel", "Lee", "Bello", "Moreau", "Sato", "Zahra", "Weber", "O'Brien", "Mehta", "Brown", "Petit", "Sow", "Keller", "Zhang", "Evans", "Mansour", "Harris", "Tanaka", "Traore", "Roy", "Gomez", "Petrov", "Walker", "Costa", "Aziz", "Mensah"]
        contacts = [Contact(id=f"contact-{i + 1}", organization_id=ORG_ID, account_id=str((i % len(accounts)) + 1), first_name=first_names[i], last_name=last_names[i], job_title=["VP Operations", "Head of Growth", "Revenue Director"][i % 3], email=f"{first_names[i].lower()}.{last_names[i].lower().replace(chr(39), '')}@example.com", phone=f"+1 415 555 {1200 + i}", is_primary=i < len(accounts)) for i in range(36)]
        statuses = ["CONTACTED", "QUALIFIED", "PROPOSAL", "NEW", "NEGOTIATION", "WON", "LOST"]
        leads = [Lead(id=str(i + 1), organization_id=ORG_ID, account_id=str((i % len(accounts)) + 1), first_name=first_names[i], last_name=last_names[i], email=f"lead.{i + 1}@example.com", phone=f"+1 415 555 {2200 + i}", job_title=["VP Operations", "Head of Growth", "Revenue Director", "COO"][i % 4], source=["Website", "LinkedIn", "Referral", "Outbound"][i % 4], status=statuses[i % len(statuses)], score=[84, 76, 92, 48, 68, 87, 56, 79][i % 8], owner_id="usr-1" if i % 2 == 0 else "usr-2", last_activity=f"{(i % 8) + 1}h ago", location=["Antananarivo, MG", "New York, US", "Paris, FR"][i % 3]) for i in range(50)]
        opportunities = [Opportunity(id=f"opp-{i + 1}", organization_id=ORG_ID, account_id=str((i % len(accounts)) + 1), name=["Enterprise Automation", "AI Sales Enablement", "Workflow Modernization"][i % 3], amount=55000 + i * 9000, currency="USD", stage=statuses[(i + 2) % len(statuses)], probability=20 + (i % 8) * 10, expected_close=date.today() + timedelta(days=20 + i), owner_id="usr-1" if i % 2 == 0 else "usr-2", age=5 + i * 2) for i in range(18)]
        activities = [Activity(id=f"act-{i + 1}", organization_id=ORG_ID, account_id=str((i % len(accounts)) + 1), lead_id=str((i % len(leads)) + 1), opportunity_id=None, type=["EMAIL", "CALL", "MEETING", "NOTE", "DEMO", "TASK"][i % 6], title=["Follow-up sent", "Discovery call", "Stakeholder meeting", "CRM note", "Product demo", "Next step created"][i % 6], description="Verified commercial activity captured in the CRM context.", occurred_at=now - timedelta(hours=i + 1), user_id="usr-1" if i % 2 == 0 else "usr-2", metadata_json={"source": "seed"}) for i in range(55)]
        tasks = [Task(id=f"task-{i + 1}", organization_id=ORG_ID, account_id=str((i % len(accounts)) + 1), lead_id=str((i % len(leads)) + 1), title=["Send proposal", "Book technical workshop", "Review security questionnaire"][i % 3], description="Deterministic demo task", priority=["HIGH", "MEDIUM", "LOW"][i % 3], owner_id="usr-1" if i % 2 == 0 else "usr-2", due_date=date.today() + timedelta(days=i % 10), status="COMPLETED" if i > 25 else "OPEN", category="Sales") for i in range(32)]
        policy = evaluate_policy(role="MANAGER", tool="update_lead_proposal", resource_organization_id=ORG_ID, actor_organization_id=ORG_ID)
        approvals = [ApprovalRequest(id=f"apr-{i + 1}", organization_id=ORG_ID, resource_type="Lead", resource_id=str(i + 1), resource_label=f"{first_names[i]} {last_names[i]} · {accounts[i % len(accounts)].name}", action_type="Change lead status", requested_by="AI Sales Assistant", requested_at=now - timedelta(minutes=8 + i * 12), current_value=leads[i].status, proposed_value="QUALIFIED", reason="Budget, decision authority and timeline were confirmed from CRM evidence.", confidence=0.92 - i * 0.01, tool_name="update_lead_proposal", tool_arguments={"lead_id": str(i + 1), "field": "status", "current_value": leads[i].status, "proposed_value": "QUALIFIED"}, risk_level="MEDIUM", policy_checks=policy.checks, evidence=["Demo completed", "Budget confirmed", "Decision-maker identified", "Pricing requested"], status="PENDING", request_id=f"req_approval_{9382 + i}", correlation_id=f"corr_acme_{i + 1}", execution_status="NOT_STARTED") for i in range(8)]
        intelligence = [AccountIntelligence(id=f"intel-{i + 1}", organization_id=ORG_ID, account_id=account.id, primary_contact_id=f"contact-{i + 1}", summary=f"{account.name} confirmed an active business need for governed enterprise automation.", main_interest="Enterprise automation and governed AI workflows", objections=["Pricing", "Implementation timeline", "Security review"], recommendation=f"Send a tailored proposal to {contacts[i].first_name} within 24 hours.", recommendation_reason="Demo, budget, authority and pricing signals are present.", confidence=0.91, email_subject=f"Next steps for {account.name}", email_body=f"Hi {contacts[i].first_name},\n\nThank you for the discussion. Here are the proposed next steps for {account.name}.", evidence=["Demo completed", "Budget confirmed", "Pricing requested"], request_id=f"req_intel_{i + 1}", correlation_id=f"corr_account_{i + 1}") for i, account in enumerate(accounts)]
        documents = [KnowledgeDocument(id=f"doc-{i + 1}", organization_id=ORG_ID, filename=["Sales Pricing Policy.pdf", "Enterprise Sales Playbook.md", "Security Policy.txt", "CRM Data Policy.pdf"][i % 4], mime_type="text/plain", size_bytes=120000 + i * 9000, status="Indexed", chunk_count=18 + i * 3, uploaded_by="usr-1", uploader_name="Sarah Jones", access_level="Admin" if i == 9 else "Sales", storage_path=f"storage/documents/{ORG_ID}/doc-{i + 1}.txt", checksum=f"checksum-{i + 1}", content_text="Enterprise sales representatives may offer up to 10% discount. Higher discounts require manager approval.", indexed_at=now) for i in range(10)]
        modules = [{"id": name.lower(), "label": name, "enabled": True, "recordCount": 100 + i * 83, "direction": "BIDIRECTIONAL" if name in {"Leads", "Tasks"} else "READ"} for i, name in enumerate(["Accounts", "Contacts", "Leads", "Opportunities", "Calls", "Emails", "Tasks"])]
        mappings = [{"id": f"map-{i + 1}", "sourceField": source, "targetField": target, "direction": "BIDIRECTIONAL" if i in {3, 4} else "CRM_TO_ARCWELL", "status": "ACTIVE"} for i, (source, target) in enumerate([("accounts.id", "account_id"), ("accounts.name", "company_name"), ("contacts.email", "contact_email"), ("leads.status", "lead_status"), ("opportunities.stage", "opportunity_stage"), ("calls.recording_url", "recording_url"), ("calls.duration", "call_duration")])]
        access_policy = [{"category": "READ", "actions": ["Accounts", "Contacts", "Leads", "Activities", "Calls", "Emails", "Tasks"]}, {"category": "CONTROLLED_WRITE", "actions": ["Create task proposal", "Update lead proposal", "Create follow-up proposal"]}, {"category": "REQUIRES_APPROVAL", "actions": ["Change lead status", "Change opportunity stage", "Send customer communication", "Schedule external appointment"]}, {"category": "FORBIDDEN", "actions": ["Delete customer", "Export customer database", "Modify user permissions", "Change payment information"]}]
        integration_names = ["SuiteCRM", "Plivo", "OpenAI", "Qdrant", "SendGrid", "n8n"]
        integrations = [Integration(id="suitecrm" if i == 0 else name.lower(), organization_id=ORG_ID, name=name, category="CRM" if i == 0 else "Platform", status="SIMULATED", environment="Demo", health="Simulated", api_version="REST API V8" if i == 0 else "Configured adapter", authentication="Configured · secret hidden", last_request=f"{38 + i * 4} sec ago", latency_ms=84 + i * 12, webhook_status="Healthy" if name in {"SuiteCRM", "Plivo", "n8n"} else "Not applicable", last_sync="38 sec ago" if i == 0 else "Not applicable", permissions=["read", "controlled proposals"], modules=modules if i == 0 else [], mappings=mappings if i == 0 else [], access_policy=access_policy if i == 0 else []) for i, name in enumerate(integration_names)]
        automation_names = ["New Lead Qualification", "Call Completed Processing", "AI CRM Update Approval", "Overdue Task Reminder", "Follow-up Recommendation", "Call Follow-up Governance", "At-risk Deal Alert", "Knowledge Re-indexing"]
        automations = [Automation(id=f"auto-{i + 1}", organization_id=ORG_ID, name=name, description=f"Governed workflow for {name.lower()}", trigger=["lead.created", "call.completed", "tool.proposed", "task.overdue", "activity.created", "call.analyzed", "opportunity.stalled", "knowledge.uploaded"][i], active=True, version=f"v2.{4 - i % 3}", owner_id="usr-1", owner_name="Revenue Operations", steps=["Validate", "Deduplicate", "Enrich", "Score", "AI Classification", "CRM Proposal", "Audit"], executions=120 + i * 41, source="SuiteCRM webhook", success_rate=98.7 - i * 0.2, last_run=f"{i + 1} min ago", avg_duration=f"{2.4 + i * 0.2:.1f}s", failures=i % 3) for i, name in enumerate(automation_names)]
        runs: list[AutomationRun] = []
        nodes: list[AutomationNodeRun] = []
        for i in range(25):
            failed = i == 5
            run = AutomationRun(id=f"run_{9382 - i}", organization_id=ORG_ID, automation_id=f"auto-{i % 8 + 1}", request_id=f"req_run_{9382 - i}", correlation_id=f"corr_run_{9382 - i}", external_event_id=f"evt_{293838 - i}", idempotency_key=f"suitecrm:{9382 - i}:{i}", signature_status="VERIFIED", status="FAILED" if failed else "SUCCESS", started_at=now - timedelta(minutes=i * 8), finished_at=now - timedelta(minutes=i * 8) + timedelta(seconds=3), duration_ms=2840 + i * 110, trigger=automations[i % 8].trigger, error="HTTP 429 · Provider rate limit" if failed else None)
            runs.append(run)
            for n, (node_name, node_type) in enumerate([("Validate payload", "VALIDATION"), ("Deduplicate event", "VALIDATION"), ("Lead enrichment", "TRANSFORM"), ("Calculate score", "TRANSFORM"), ("AI qualification", "AI"), ("CRM proposal", "CRM"), ("Audit event", "AUDIT")]):
                node_failed = failed and n == 2
                pending = failed and n > 2
                nodes.append(AutomationNodeRun(id=f"node-{i + 1}-{n + 1}", automation_run_id=run.id, name=node_name, type=node_type, status="FAILED" if node_failed else "PENDING" if pending else "SUCCESS", duration_ms=84 + n * 110, input={"event": run.trigger}, output={} if node_failed or pending else {"valid": True}, model="arcwell-deterministic-v1" if node_type == "AI" else None, input_tokens=1102 if node_type == "AI" else None, output_tokens=182 if node_type == "AI" else None, estimated_cost=0 if node_type == "AI" else None, confidence=91 if node_type == "AI" else None, attempt=2 if node_failed else 1, max_attempts=4, error="HTTP 429 · Provider rate limit" if node_failed else None))
        calls: list[Call] = []
        transcripts: list[CallTranscriptSegment] = []
        for i in range(16):
            call = Call(id=f"call-{i + 1}", organization_id=ORG_ID, account_id=str(i % len(accounts) + 1), contact_id=f"contact-{i % len(accounts) + 1}", sales_agent_id="usr-1" if i % 2 == 0 else "usr-2", occurred_at=now - timedelta(days=i), duration_seconds=1122 + i * 17, provider="Plivo" if i % 2 == 0 else "Twilio", sentiment="POSITIVE" if i % 3 else "NEUTRAL", intent="HIGH" if i < 8 else "MEDIUM", disposition="Demo completed", follow_up_required=True, status="ANALYZED", summary="The customer expressed strong interest in the Enterprise automation package. Pricing and implementation timeline remain the main objections.", objections=["Pricing", "Implementation timeline", "Security review"], quality={"overall": 86 - i % 8, "scriptAdherence": 91, "discoveryQuality": 84, "objectionHandling": 79, "nextStepClarity": 92, "talkRatio": 44, "listenRatio": 56}, confidence=0.92, request_id=f"req_call_{i + 1}", correlation_id=f"corr_call_{i + 1}", proposed_actions=[{"type": "Lead status", "currentValue": "CONTACTED", "proposedValue": "QUALIFIED"}, {"type": "Create task", "currentValue": "No task", "proposedValue": "Send pricing proposal tomorrow"}])
            calls.append(call)
            transcripts.extend([CallTranscriptSegment(id=f"seg-{i + 1}-1", call_id=call.id, start_seconds=0, speaker="Sarah" if i % 2 == 0 else "Alex", role="AGENT", text="Thanks for joining. I would like to understand your priorities."), CallTranscriptSegment(id=f"seg-{i + 1}-2", call_id=call.id, start_seconds=18, speaker=contacts[i % len(accounts)].first_name, role="CUSTOMER", text="We are interested, but pricing, implementation timeline and security review matter."), CallTranscriptSegment(id=f"seg-{i + 1}-3", call_id=call.id, start_seconds=94, speaker="Sarah" if i % 2 == 0 else "Alex", role="AGENT", text="I will send a tailored Enterprise proposal tomorrow.")])
        scores = [LeadScoreSnapshot(id=f"score-{i + 1}", organization_id=ORG_ID, lead_id=str(i + 1), previous_score=max(0, leads[i].score - 22), current_score=leads[i].score, rule_score=min(100, leads[i].score + 4), engagement_score=max(0, leads[i].score - 3), semantic_score=max(0, leads[i].score - 8), factors=[{"label": "Budget confirmed", "points": 20}, {"label": "Demo completed", "points": 15}]) for i in range(10)]
        audits = [AuditEvent(id=f"aud-{i + 1}", organization_id=ORG_ID, timestamp=now - timedelta(minutes=i * 5), actor_user_id="usr-1", actor_name="Sarah Jones", event=["AI_ACTION_APPROVED", "APPROVAL_REQUESTED", "LEAD_UPDATED", "AUTOMATION_COMPLETED"][i % 4], resource_type="Lead", resource_id=str(i % 50 + 1), resource_label=f"Lead #{i % 50 + 1}", action="Governed CRM lifecycle event", before={"status": "CONTACTED"}, after={"status": "QUALIFIED"}, request_id=f"req_audit_{9000 + i}", correlation_id=f"corr_audit_{9000 + i}", status="Success", metadata_json={}) for i in range(50)]
        # Explicit phases keep the demo deterministic even without ORM relationships
        # on every write-only foreign key.
        session.add(organization)
        await session.flush()
        session.add_all(users)
        await session.flush()
        session.add_all(accounts)
        await session.flush()
        session.add_all(contacts)
        await session.flush()
        session.add_all(leads)
        await session.flush()
        session.add_all(opportunities)
        await session.flush()
        session.add_all(activities + tasks + approvals + intelligence + documents + integrations + automations)
        await session.flush()
        session.add_all(runs + calls + scores + audits)
        await session.flush()
        session.add_all(nodes + transcripts)
        await session.commit()
        from app.rag.vector_store import QdrantVectorStore, vector_store

        if isinstance(vector_store, QdrantVectorStore):
            for document in documents:
                await vector_store.index_document(document)
        print("Seeded Arcwell demo organization and golden CRM/AI records")


if __name__ == "__main__":
    asyncio.run(seed())
