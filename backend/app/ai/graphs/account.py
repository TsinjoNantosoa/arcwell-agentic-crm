from time import perf_counter
from typing import Any, TypedDict, cast

from sqlalchemy import select

from app.db.base import new_id
from app.models.entities import Account, AccountIntelligence, Activity, AIRequest, ApprovalRequest, AuditEvent, Contact, Lead, Opportunity, Task
from app.rag.vector_store import vector_store
from app.services.model_pricing import ModelPricingRegistry
from app.services.tool_proposals import register_tool_proposal

try:
    from langgraph.graph import END, START, StateGraph
except ImportError:  # Windows application-control policies can block optional native wheels.
    END = START = StateGraph = None  # type: ignore[assignment,misc]


class AccountGraphState(TypedDict, total=False):
    request_id: str
    correlation_id: str
    organization_id: str
    user_id: str
    account_id: str
    account: dict[str, object]
    contacts: list[dict[str, object]]
    activities: list[dict[str, object]]
    tasks: list[dict[str, object]]
    opportunities: list[dict[str, object]]
    leads: list[dict[str, object]]
    retrieved_documents: list[dict[str, object]]
    context: str
    summary: str
    recommendation: dict[str, object]
    draft: dict[str, str]
    proposed_actions: list[dict[str, object]]
    policy_decisions: list[dict[str, object]]
    errors: list[str]
    persisted_item: object


def _validate(state: AccountGraphState) -> AccountGraphState:
    return {"errors": []} if state.get("account_id") else {"errors": ["account_id is required"]}


def _authorize(state: AccountGraphState) -> AccountGraphState:
    return {"policy_decisions": [{"decision": "ALLOW", "reason": "Actor and tenant were validated before graph invocation"}]}


def _build_context(state: AccountGraphState) -> AccountGraphState:
    account = state.get("account", {})
    contacts = state.get("contacts", [])
    activities = state.get("activities", [])
    opportunities = state.get("opportunities", [])
    lines = [f"Account: {account.get('name', 'Unknown')} ({account.get('industry', 'industry not recorded')})."]
    if contacts:
        lines.append("Contacts: " + "; ".join(f"{item.get('name')}, {item.get('jobTitle')}" for item in contacts[:3]) + ".")
    if opportunities:
        lines.append("Opportunities: " + "; ".join(f"{item.get('name')}, stage {item.get('stage')}, amount {item.get('amount')}" for item in opportunities[:5]) + ".")
    if activities:
        lines.append("Recent activity: " + "; ".join(f"{item.get('title')} - {str(item.get('description', '')).rstrip('.')}" for item in activities[:8]) + ".")
    return {"context": "\n".join(lines)}


def _safety(state: AccountGraphState) -> AccountGraphState:
    return {"policy_decisions": [*state.get("policy_decisions", []), {"decision": "ALLOW", "reason": "Context contains read-only CRM evidence"}]}


def build_account_graph():
    if StateGraph is None:
        class LocalGraph:
            async def ainvoke(self, state: AccountGraphState) -> AccountGraphState:
                state.update(_validate(state))
                state.update(_authorize(state))
                state.update(_build_context(state))
                state.update(_safety(state))
                return state

        return LocalGraph()
    graph = StateGraph(AccountGraphState)
    graph.add_node("validate_request", _validate)
    graph.add_node("authorize_actor", _authorize)
    graph.add_node("build_context", _build_context)
    graph.add_node("safety_check", _safety)
    graph.add_edge(START, "validate_request")
    graph.add_edge("validate_request", "authorize_actor")
    graph.add_edge("authorize_actor", "build_context")
    graph.add_edge("build_context", "safety_check")
    graph.add_edge("safety_check", END)
    return graph.compile()


account_graph = build_account_graph()


async def execute_account_intelligence_graph(*, session: Any, user: Any, account_id: str, request_id: str, correlation_id: str, provider: Any) -> AccountGraphState:
    """Run loading, retrieval, generation, policy and persistence inside LangGraph."""
    started = perf_counter()

    async def load_crm(state: AccountGraphState) -> AccountGraphState:
        account = await session.scalar(select(Account).where(Account.id == account_id, Account.organization_id == user.organization_id))
        if account is None:
            return {"errors": ["ACCOUNT_NOT_FOUND"]}
        contact = await session.scalar(select(Contact).where(Contact.account_id == account_id, Contact.organization_id == user.organization_id).order_by(Contact.is_primary.desc()))
        if contact is None:
            return {"errors": ["CONTACT_NOT_FOUND"]}
        activities = list((await session.scalars(select(Activity).where(Activity.account_id == account_id, Activity.organization_id == user.organization_id).limit(10))).all())
        tasks = list((await session.scalars(select(Task).where(Task.account_id == account_id, Task.organization_id == user.organization_id).limit(10))).all())
        opportunities = list((await session.scalars(select(Opportunity).where(Opportunity.account_id == account_id, Opportunity.organization_id == user.organization_id).limit(10))).all())
        leads = list((await session.scalars(select(Lead).where(Lead.account_id == account_id, Lead.organization_id == user.organization_id).limit(10))).all())
        return {"account": {"id": account.id, "name": account.name, "industry": account.industry}, "contacts": [{"id": contact.id, "name": f"{contact.first_name} {contact.last_name}", "first_name": contact.first_name, "jobTitle": contact.job_title}], "activities": [{"title": value.title, "description": value.description} for value in activities], "tasks": [{"title": value.title, "status": value.status} for value in tasks], "opportunities": [{"id": value.id, "name": value.name, "stage": value.stage, "amount": value.amount} for value in opportunities], "leads": [{"id": value.id, "status": value.status, "name": f"{value.first_name} {value.last_name}"} for value in leads]}

    async def retrieve(state: AccountGraphState) -> AccountGraphState:
        account = state.get("account", {})
        chunks = await vector_store.search(organization_id=user.organization_id, role=user.role, query=f"{account.get('name', '')} {account.get('industry', '')}", session=session)
        return {"retrieved_documents": [{"document": value.document, "page": value.page, "excerpt": value.excerpt} for value in chunks]}

    async def generate(state: AccountGraphState) -> AccountGraphState:
        context = _build_context(state)["context"]
        evidence = "\n".join(str(value.get("excerpt", "")) for value in state.get("retrieved_documents", []))
        grounded_context = f"{context}\nAuthorized knowledge evidence:\n{evidence}"
        candidates = [{"id": str(value["id"]), "status": str(value["status"]), "resource_type": "Lead"} for value in state.get("leads", [])]
        output = await provider.analyze_account(grounded_context, candidates)
        draft = output.email_draft.model_dump() if output.email_draft else {"subject": "", "body": ""}
        return {"context": grounded_context, "summary": output.summary, "recommendation": output.recommendation.model_dump(by_alias=False), "draft": draft, "proposed_actions": [value.model_dump(by_alias=False) for value in output.proposed_actions]}

    async def persist(state: AccountGraphState) -> AccountGraphState:
        account = state["account"]
        contact = state["contacts"][0]
        recommendation = state["recommendation"]
        draft = state["draft"]
        confidence = cast(float, recommendation["confidence"])
        evidence = cast(list[str], recommendation["evidence"])
        item = AccountIntelligence(id=new_id(), organization_id=user.organization_id, account_id=str(account["id"]), primary_contact_id=str(contact["id"]), summary=state["summary"], main_interest=str(recommendation["action"]), objections=[], recommendation=str(recommendation["action"]), recommendation_reason=str(recommendation["reason"]), confidence=confidence, email_subject=draft["subject"], email_body=draft["body"], evidence=evidence, request_id=request_id, correlation_id=correlation_id)
        latency = int((perf_counter() - started) * 1000)
        input_tokens = max(1, len(state["context"]) // 4)
        output_tokens = max(1, (len(state["summary"]) + len(draft["body"])) // 4)
        session.add_all([item, AIRequest(id=new_id(), organization_id=user.organization_id, user_id=user.id, request_id=request_id, correlation_id=correlation_id, feature="account_analyze", provider=provider.name, model=provider.model, status="SUCCESS", input_tokens=input_tokens, output_tokens=output_tokens, latency_ms=latency, estimated_cost=ModelPricingRegistry.estimate(provider=provider.name, input_tokens=input_tokens, output_tokens=output_tokens), structured_output_valid=True), AuditEvent(id=new_id(), organization_id=user.organization_id, actor_user_id=user.id, actor_name=user.name, event="ACCOUNT_INTELLIGENCE_GENERATED", resource_type="Account", resource_id=str(account["id"]), resource_label=str(account["name"]), action="LangGraph analysis", before=None, after={"recommendation": recommendation["action"]}, request_id=request_id, correlation_id=correlation_id, status="Success", metadata_json={"provider": provider.name, "model": provider.model, "graph": "account-intelligence-v3"})])
        lead_labels = {str(value["id"]): f"{value['name']} · {account['name']}" for value in state.get("leads", [])}
        for action in state.get("proposed_actions", []):
            # Re-running this agent must not queue the same pending decision twice.
            duplicate = await session.scalar(select(ApprovalRequest.id).where(ApprovalRequest.organization_id == user.organization_id, ApprovalRequest.requested_by == "Account Intelligence Agent", ApprovalRequest.resource_type == str(action["resource_type"]), ApprovalRequest.resource_id == str(action["resource_id"]), ApprovalRequest.tool_name == str(action["tool_name"]), ApprovalRequest.proposed_value == str(action["proposed_value"]), ApprovalRequest.status == "PENDING").limit(1))
            if duplicate is not None:
                continue
            await register_tool_proposal(session, organization_id=user.organization_id, user_id=user.id, user_name=user.name, role=user.role, request_id=request_id, correlation_id=correlation_id, account_id=str(account["id"]), resource_type=str(action["resource_type"]), resource_id=str(action["resource_id"]), resource_label=lead_labels.get(str(action["resource_id"]), str(action["resource_id"])), agent="Account Intelligence Agent", tool_name=str(action["tool_name"]), arguments=cast(dict[str, object], action["arguments"]), current_value=str(action["current_value"]), proposed_value=str(action["proposed_value"]), reason=str(action["reason"]), evidence=evidence, confidence=float(cast(float, action["confidence"])), risk_level=str(action["risk_level"]))
        await session.commit()
        return {"persisted_item": item}  # type: ignore[typeddict-unknown-key]

    if StateGraph is None:
        state: AccountGraphState = {"account_id": account_id, "request_id": request_id, "correlation_id": correlation_id, "organization_id": user.organization_id, "user_id": user.id, "errors": []}
        for node in (load_crm, retrieve, generate, persist):
            state.update(await node(state))
        return state
    graph = StateGraph(AccountGraphState)
    graph.add_node("validate", _validate)
    graph.add_node("load_tenant_crm", load_crm)
    graph.add_node("retrieve_authorized_rag", retrieve)
    graph.add_node("generate_structured_outputs", generate)
    graph.add_node("evaluate_policy", _safety)
    graph.add_node("persist_and_audit", persist)
    graph.add_edge(START, "validate")
    graph.add_edge("validate", "load_tenant_crm")
    graph.add_edge("load_tenant_crm", "retrieve_authorized_rag")
    graph.add_edge("retrieve_authorized_rag", "generate_structured_outputs")
    graph.add_edge("generate_structured_outputs", "evaluate_policy")
    graph.add_edge("evaluate_policy", "persist_and_audit")
    graph.add_edge("persist_and_audit", END)
    return await graph.compile().ainvoke({"account_id": account_id, "request_id": request_id, "correlation_id": correlation_id, "organization_id": user.organization_id, "user_id": user.id, "errors": []})
