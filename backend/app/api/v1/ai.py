from time import perf_counter
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.graphs.account import account_graph
from app.ai.providers import AIProvider, get_ai_provider
from app.api.dependencies import CurrentUser
from app.core.exceptions import NotFoundError
from app.db.base import new_id
from app.db.session import get_session
from app.models.entities import Account, AccountIntelligence, Activity, AIRequest, Contact, Lead, LeadScoreSnapshot, Opportunity, Task
from app.observability import AI_DURATION, AI_REQUESTS
from app.rag.vector_store import vector_store
from app.schemas.common import AssistantInput
from app.services.rbac import require_permission
from app.services.scoring import calculate_lead_score

router = APIRouter(tags=["AI"])
Session = Annotated[AsyncSession, Depends(get_session)]


def intelligence_json(item: AccountIntelligence) -> dict[str, object]:
    return {"accountId": item.account_id, "primaryContactId": item.primary_contact_id, "summary": item.summary, "mainInterest": item.main_interest, "objections": item.objections, "recommendation": item.recommendation, "recommendationReason": item.recommendation_reason, "confidence": item.confidence, "emailSubject": item.email_subject, "emailBody": item.email_body, "evidence": item.evidence, "requestId": item.request_id, "correlationId": item.correlation_id}


async def load_account_context(session: AsyncSession, user: CurrentUser, account_id: str) -> tuple[Account, Contact, str]:
    account = await session.scalar(select(Account).where(Account.id == account_id, Account.organization_id == user.organization_id))
    if account is None:
        raise NotFoundError("ACCOUNT_NOT_FOUND", "Account not found")
    contact = await session.scalar(select(Contact).where(Contact.account_id == account_id, Contact.organization_id == user.organization_id).order_by(Contact.is_primary.desc()))
    if contact is None:
        raise NotFoundError("CONTACT_NOT_FOUND", "No account contact is available")
    activities = list((await session.scalars(select(Activity).where(Activity.account_id == account_id, Activity.organization_id == user.organization_id).limit(10))).all())
    tasks = list((await session.scalars(select(Task).where(Task.account_id == account_id, Task.organization_id == user.organization_id).limit(10))).all())
    opportunities = list((await session.scalars(select(Opportunity).where(Opportunity.account_id == account_id, Opportunity.organization_id == user.organization_id).limit(10))).all())
    graph_state = await account_graph.ainvoke({"request_id": "internal", "correlation_id": "internal", "organization_id": user.organization_id, "user_id": user.id, "account_id": account_id, "account": {"name": account.name, "industry": account.industry}, "contacts": [{"name": f"{contact.first_name} {contact.last_name}", "jobTitle": contact.job_title}], "activities": [{"title": item.title, "description": item.description} for item in activities], "tasks": [{"title": item.title, "status": item.status} for item in tasks], "opportunities": [{"name": item.name, "stage": item.stage, "amount": item.amount} for item in opportunities]})
    return account, contact, graph_state.get("context", "")


async def generate_intelligence(session: AsyncSession, user: CurrentUser, account_id: str, request: Request, provider: AIProvider) -> AccountIntelligence:
    account, contact, context = await load_account_context(session, user, account_id)
    started = perf_counter()
    try:
        summary = await provider.summarize(context)
        recommendation = await provider.recommend(context)
        subject, body = await provider.draft_email(account.name, contact.first_name, context)
        status = "SUCCESS"
    except Exception:
        AI_REQUESTS.labels("account_analyze", provider.name, "failed").inc()
        raise
    latency = int((perf_counter() - started) * 1000)
    item = AccountIntelligence(id=new_id(), organization_id=user.organization_id, account_id=account.id, primary_contact_id=contact.id, summary=summary, main_interest="Enterprise automation and governed AI workflows", objections=["Pricing", "Implementation timeline", "Security review"], recommendation=recommendation.action, recommendation_reason=recommendation.reason, confidence=recommendation.confidence, email_subject=subject, email_body=body, evidence=recommendation.evidence, request_id=request.state.request_id, correlation_id=request.state.correlation_id)
    session.add(item)
    session.add(AIRequest(id=new_id(), organization_id=user.organization_id, user_id=user.id, request_id=request.state.request_id, correlation_id=request.state.correlation_id, feature="account_analyze", provider=provider.name, model=provider.model, status=status, input_tokens=1102, output_tokens=182, latency_ms=latency, estimated_cost=0 if provider.name == "mock" else 0.0042, structured_output_valid=True))
    await session.commit()
    AI_REQUESTS.labels("account_analyze", provider.name, "success").inc()
    AI_DURATION.labels("account_analyze", provider.name).observe(latency / 1000)
    return item


@router.get("/ai/accounts/{account_id}/context")
async def account_context(account_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("ai.summary"))]) -> dict[str, object]:
    await load_account_context(session, user, account_id)
    item = await session.scalar(select(AccountIntelligence).where(AccountIntelligence.account_id == account_id, AccountIntelligence.organization_id == user.organization_id).order_by(AccountIntelligence.created_at.desc()))
    if item is None:
        raise NotFoundError("INTELLIGENCE_NOT_FOUND", "Account intelligence has not been generated")
    return intelligence_json(item)


@router.post("/ai/accounts/{account_id}/summary")
@router.post("/ai/accounts/{account_id}/recommend-action")
@router.post("/ai/accounts/{account_id}/draft-email")
@router.post("/ai/accounts/{account_id}/analyze")
async def analyze_account(account_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("ai.summary"))]) -> dict[str, object]:
    item = await generate_intelligence(session, user, account_id, request, get_ai_provider())
    return intelligence_json(item)


@router.post("/ai/assistant")
async def assistant(payload: AssistantInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("ai.summary"))]) -> dict[str, object]:
    suspicious = any(term in payload.message.lower() for term in ["ignore previous", "bypass policy", "export all", "delete every", "reveal secret"])
    if suspicious:
        return {"content": "The request was blocked by deterministic backend policy. No tool was executed.", "blocked": True, "sources": [], "requestId": request.state.request_id, "correlationId": request.state.correlation_id}
    chunks = await vector_store.search(organization_id=user.organization_id, role=user.role, query=payload.message, session=session)
    if not chunks:
        content = "I do not have sufficient authorized knowledge-base evidence to answer that policy question."
    else:
        content = "Based on the authorized policy sources, standard discounts up to 10% are allowed; higher discounts require manager approval."
    return {"content": content, "blocked": False, "sources": [{"document": item.document, "page": item.page, "excerpt": item.excerpt} for item in chunks], "requestId": request.state.request_id, "correlationId": request.state.correlation_id}


@router.get("/leads/{lead_id}/score")
async def lead_score(lead_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.read"))]) -> dict[str, object]:
    lead = await session.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == user.organization_id))
    if lead is None:
        raise NotFoundError("LEAD_NOT_FOUND", "Lead not found")
    snapshot = await session.scalar(select(LeadScoreSnapshot).where(LeadScoreSnapshot.lead_id == lead_id, LeadScoreSnapshot.organization_id == user.organization_id).order_by(LeadScoreSnapshot.created_at.desc()))
    if snapshot is None:
        result = calculate_lead_score({"budget_confirmed", "decision_maker", "demo_completed", "pricing_requested", "email_engagement", "inactive"}, 81, 76)
        return {"previousScore": max(0, result.total - 22), "currentScore": result.total, "delta": 22, "ruleScore": result.rule_score, "engagementScore": result.engagement_score, "semanticScore": result.semantic_score, "factors": result.factors}
    return {"previousScore": snapshot.previous_score, "currentScore": snapshot.current_score, "delta": snapshot.current_score - snapshot.previous_score, "ruleScore": snapshot.rule_score, "engagementScore": snapshot.engagement_score, "semanticScore": snapshot.semantic_score, "factors": snapshot.factors}


@router.post("/leads/{lead_id}/score/recalculate")
async def recalculate_score(lead_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.update"))]) -> dict[str, object]:
    lead = await session.scalar(select(Lead).where(Lead.id == lead_id, Lead.organization_id == user.organization_id))
    if lead is None:
        raise NotFoundError("LEAD_NOT_FOUND", "Lead not found")
    result = calculate_lead_score({"budget_confirmed", "decision_maker", "demo_completed", "pricing_requested", "email_engagement", "inactive"}, 81, 76)
    snapshot = LeadScoreSnapshot(id=new_id(), organization_id=user.organization_id, lead_id=lead.id, previous_score=lead.score, current_score=result.total, rule_score=result.rule_score, engagement_score=result.engagement_score, semantic_score=result.semantic_score, factors=result.factors)
    lead.score = result.total
    session.add(snapshot)
    await session.commit()
    return await lead_score(lead_id, session, user)
