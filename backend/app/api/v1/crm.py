from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.dependencies import CurrentUser
from app.core.exceptions import NotFoundError
from app.db.base import new_id
from app.db.session import get_session
from app.models.entities import Account, Activity, AuditEvent, Contact, Lead, Opportunity, Task, User
from app.schemas.common import AccountInput, ActivityInput, ContactInput, LeadInput, LeadPatch, OpportunityInput, TaskInput
from app.services.rbac import require_permission

router = APIRouter(tags=["CRM"])
Session = Annotated[AsyncSession, Depends(get_session)]


def account_json(item: Account, opportunities: int = 0) -> dict[str, object]:
    return {"id": item.id, "name": item.name, "industry": item.industry, "website": item.website, "location": item.location, "employees": item.employees, "status": item.status, "owner": item.owner.name if item.owner else "Unassigned", "pipelineValue": item.pipeline_value, "score": item.score, "opportunities": opportunities, "lastActivity": item.last_activity, "description": item.description}


def lead_json(item: Lead) -> dict[str, object]:
    return {"id": item.id, "firstName": item.first_name, "lastName": item.last_name, "email": item.email, "phone": item.phone, "companyId": item.account_id, "company": item.account.name, "jobTitle": item.job_title, "source": item.source, "status": item.status, "score": item.score, "owner": item.owner.name if item.owner else "Unassigned", "lastActivity": item.last_activity, "createdAt": item.created_at.strftime("%b %d, %Y"), "location": item.location}


def contact_json(item: Contact) -> dict[str, object]:
    return {"id": item.id, "accountId": item.account_id, "firstName": item.first_name, "lastName": item.last_name, "jobTitle": item.job_title, "email": item.email, "phone": item.phone, "isPrimary": item.is_primary, "createdAt": item.created_at.isoformat(), "updatedAt": item.updated_at.isoformat()}


def opportunity_json(item: Opportunity) -> dict[str, object]:
    return {"id": item.id, "name": item.name, "company": item.account.name, "amount": item.amount, "currency": item.currency, "stage": item.stage, "probability": item.probability, "expectedClose": item.expected_close.isoformat(), "owner": item.owner.name if item.owner else "Unassigned", "age": item.age}


def task_json(item: Task) -> dict[str, object]:
    return {"id": item.id, "title": item.title, "relatedTo": item.account.name, "priority": item.priority, "owner": item.owner.name if item.owner else "Unassigned", "dueDate": item.due_date.isoformat(), "status": item.status, "category": item.category}


def activity_json(item: Activity) -> dict[str, object]:
    return {"id": item.id, "type": item.type, "title": item.title, "description": item.description, "date": item.occurred_at.isoformat(), "user": item.user.name if item.user else "System"}


async def audit(session: AsyncSession, user: CurrentUser, request: Request, event: str, resource_type: str, resource_id: str, label: str, action: str, before: dict[str, object] | None, after: dict[str, object] | None) -> None:
    session.add(AuditEvent(organization_id=user.organization_id, actor_user_id=user.id, actor_name=user.name, event=event, resource_type=resource_type, resource_id=resource_id, resource_label=label, action=action, before=before, after=after, request_id=request.state.request_id, correlation_id=request.state.correlation_id, status="Success", metadata_json={}))


async def tenant_account(session: AsyncSession, user: CurrentUser, account_id: str) -> Account:
    item = await session.scalar(select(Account).options(selectinload(Account.owner)).where(Account.id == account_id, Account.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("ACCOUNT_NOT_FOUND", "Account not found")
    return item


async def tenant_contact(session: AsyncSession, user: CurrentUser, contact_id: str) -> Contact:
    item = await session.scalar(select(Contact).where(Contact.id == contact_id, Contact.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("CONTACT_NOT_FOUND", "Contact not found")
    return item


@router.get("/accounts")
async def accounts(session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))], search: str | None = None, limit: int = Query(100, le=200), offset: int = 0) -> list[dict[str, object]]:
    query = select(Account).options(selectinload(Account.owner)).where(Account.organization_id == user.organization_id)
    if search:
        query = query.where(Account.name.ilike(f"%{search}%"))
    items = list((await session.scalars(query.order_by(Account.name).limit(limit).offset(offset))).all())
    counts = dict((await session.execute(select(Opportunity.account_id, func.count()).where(Opportunity.organization_id == user.organization_id).group_by(Opportunity.account_id))).all())
    return [account_json(item, int(counts.get(item.id, 0))) for item in items]


@router.get("/accounts/{account_id}")
async def account_detail(account_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> dict[str, object]:
    item = await tenant_account(session, user, account_id)
    count = await session.scalar(select(func.count()).select_from(Opportunity).where(Opportunity.account_id == item.id, Opportunity.organization_id == user.organization_id))
    return account_json(item, int(count or 0))


@router.post("/accounts", status_code=201)
async def create_account(payload: AccountInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.update"))]) -> dict[str, object]:
    item = Account(id=new_id(), organization_id=user.organization_id, **payload.model_dump(by_alias=False))
    session.add(item)
    await audit(session, user, request, "ACCOUNT_CREATED", "Account", item.id, item.name, "Account created", None, {"name": item.name})
    await session.commit()
    await session.refresh(item)
    return account_json(item)


@router.patch("/accounts/{account_id}")
async def patch_account(account_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.update"))], payload: dict[str, object] = Body(...)) -> dict[str, object]:
    item = await tenant_account(session, user, account_id)
    allowed = {"name", "industry", "website", "location", "employees", "status", "description", "score"}
    before = {key: getattr(item, key) for key in allowed if key in payload}
    for key, value in payload.items():
        snake = {"pipelineValue": "pipeline_value"}.get(key, key)
        if snake in allowed:
            setattr(item, snake, value)
    await audit(session, user, request, "ACCOUNT_UPDATED", "Account", item.id, item.name, "Account updated", before, payload)
    await session.commit()
    return account_json(item)


@router.get("/contacts")
async def contacts(session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))], account_id: str | None = None) -> list[dict[str, object]]:
    query = select(Contact).where(Contact.organization_id == user.organization_id)
    if account_id:
        await tenant_account(session, user, account_id)
        query = query.where(Contact.account_id == account_id)
    return [contact_json(item) for item in (await session.scalars(query.order_by(Contact.last_name, Contact.first_name))).all()]


@router.get("/contacts/{contact_id}")
async def contact_detail(contact_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> dict[str, object]:
    return contact_json(await tenant_contact(session, user, contact_id))


@router.post("/contacts", status_code=201)
async def create_contact(payload: ContactInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.update"))]) -> dict[str, object]:
    await tenant_account(session, user, payload.account_id)
    item = Contact(id=new_id(), organization_id=user.organization_id, **payload.model_dump(by_alias=False))
    session.add(item)
    await audit(session, user, request, "CONTACT_CREATED", "Contact", item.id, f"{item.first_name} {item.last_name}", "Contact created", None, {"email": item.email})
    await session.commit()
    return contact_json(item)


@router.patch("/contacts/{contact_id}")
async def patch_contact(contact_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.update"))], payload: dict[str, object] = Body(...)) -> dict[str, object]:
    item = await tenant_contact(session, user, contact_id)
    allowed = {"first_name", "last_name", "job_title", "email", "phone", "is_primary"}
    changes = {to_snake: value for key, value in payload.items() if (to_snake := {"firstName": "first_name", "lastName": "last_name", "jobTitle": "job_title", "isPrimary": "is_primary"}.get(key, key)) in allowed}
    before = {key: getattr(item, key) for key in changes}
    for key, value in changes.items():
        setattr(item, key, value)
    await audit(session, user, request, "CONTACT_UPDATED", "Contact", item.id, f"{item.first_name} {item.last_name}", "Contact updated", before, changes)
    await session.commit()
    return contact_json(item)


@router.get("/leads")
async def leads(session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.read"))], status: str | None = None, owner: str | None = None, search: str | None = None, limit: int = Query(100, le=200), offset: int = 0) -> list[dict[str, object]]:
    query = select(Lead).options(selectinload(Lead.account), selectinload(Lead.owner)).where(Lead.organization_id == user.organization_id)
    if status:
        query = query.where(Lead.status == status)
    if owner:
        query = query.join(User, Lead.owner_id == User.id).where(User.name == owner)
    if search:
        query = query.where(or_(Lead.first_name.ilike(f"%{search}%"), Lead.last_name.ilike(f"%{search}%"), Lead.email.ilike(f"%{search}%")))
    items = (await session.scalars(query.order_by(Lead.created_at.desc()).limit(limit).offset(offset))).all()
    return [lead_json(item) for item in items]


@router.get("/leads/{lead_id}")
async def lead_detail(lead_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.read"))]) -> dict[str, object]:
    item = await session.scalar(select(Lead).options(selectinload(Lead.account), selectinload(Lead.owner)).where(Lead.id == lead_id, Lead.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("LEAD_NOT_FOUND", "Lead not found")
    return lead_json(item)


@router.post("/leads", status_code=201)
async def create_lead(payload: LeadInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.create"))]) -> dict[str, object]:
    await tenant_account(session, user, payload.company_id)
    values = payload.model_dump(exclude={"company_id"}, by_alias=False)
    item = Lead(id=new_id(), organization_id=user.organization_id, account_id=payload.company_id, last_activity="Just now", **values)
    session.add(item)
    await audit(session, user, request, "LEAD_CREATED", "Lead", item.id, f"{item.first_name} {item.last_name}", "Lead created", None, {"status": item.status})
    await session.commit()
    return await lead_detail(item.id, session, user)


@router.patch("/leads/{lead_id}")
async def patch_lead(lead_id: str, payload: LeadPatch, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.update"))]) -> dict[str, object]:
    item = await session.scalar(select(Lead).options(selectinload(Lead.account), selectinload(Lead.owner)).where(Lead.id == lead_id, Lead.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("LEAD_NOT_FOUND", "Lead not found")
    changes = payload.model_dump(exclude_none=True, by_alias=False)
    before = {key: getattr(item, key) for key in changes}
    for key, value in changes.items():
        setattr(item, key, value)
    await audit(session, user, request, "LEAD_UPDATED", "Lead", item.id, f"{item.first_name} {item.last_name}", "Lead updated", before, changes)
    await session.commit()
    return lead_json(item)


async def list_activities(session: AsyncSession, user: CurrentUser, account_id: str | None = None) -> list[dict[str, object]]:
    query = select(Activity).options(selectinload(Activity.user)).where(Activity.organization_id == user.organization_id)
    if account_id:
        await tenant_account(session, user, account_id)
        query = query.where(Activity.account_id == account_id)
    return [activity_json(item) for item in (await session.scalars(query.order_by(Activity.occurred_at.desc()).limit(200))).all()]


@router.get("/activities")
async def activities(session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> list[dict[str, object]]:
    return await list_activities(session, user)


@router.get("/accounts/{account_id}/activities")
async def account_activities(account_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("account.read"))]) -> list[dict[str, object]]:
    return await list_activities(session, user, account_id)


@router.post("/activities", status_code=201)
async def create_activity(payload: ActivityInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("lead.update"))]) -> dict[str, object]:
    if payload.account_id:
        await tenant_account(session, user, payload.account_id)
    item = Activity(id=new_id(), organization_id=user.organization_id, user_id=user.id, occurred_at=datetime.now(UTC), metadata_json={}, **payload.model_dump(by_alias=False))
    session.add(item)
    await audit(session, user, request, "ACTIVITY_CREATED", "Activity", item.id, item.title, "Activity created", None, {"type": item.type})
    await session.commit()
    await session.refresh(item)
    item.user = await session.get(User, user.id)
    return activity_json(item)


@router.get("/opportunities")
async def opportunities(session: Session, user: Annotated[CurrentUser, Depends(require_permission("opportunity.read"))], account_id: str | None = None) -> list[dict[str, object]]:
    query = select(Opportunity).options(selectinload(Opportunity.account), selectinload(Opportunity.owner)).where(Opportunity.organization_id == user.organization_id)
    if account_id:
        query = query.where(Opportunity.account_id == account_id)
    return [opportunity_json(item) for item in (await session.scalars(query)).all()]


@router.get("/opportunities/{opportunity_id}")
async def opportunity_detail(opportunity_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("opportunity.read"))]) -> dict[str, object]:
    item = await session.scalar(select(Opportunity).options(selectinload(Opportunity.account), selectinload(Opportunity.owner)).where(Opportunity.id == opportunity_id, Opportunity.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("OPPORTUNITY_NOT_FOUND", "Opportunity not found")
    return opportunity_json(item)


@router.post("/opportunities", status_code=201)
async def create_opportunity(payload: OpportunityInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("opportunity.update"))]) -> dict[str, object]:
    await tenant_account(session, user, payload.account_id)
    values = payload.model_dump(exclude={"account_id", "expected_close"}, by_alias=False)
    item = Opportunity(id=new_id(), organization_id=user.organization_id, account_id=payload.account_id, expected_close=date.fromisoformat(payload.expected_close), **values)
    session.add(item)
    await audit(session, user, request, "OPPORTUNITY_CREATED", "Opportunity", item.id, item.name, "Opportunity created", None, {"stage": item.stage})
    await session.commit()
    return await opportunity_detail(item.id, session, user)


@router.patch("/opportunities/{opportunity_id}")
async def patch_opportunity(opportunity_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("opportunity.update"))], payload: dict[str, object] = Body(...)) -> dict[str, object]:
    item = await session.scalar(select(Opportunity).where(Opportunity.id == opportunity_id, Opportunity.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("OPPORTUNITY_NOT_FOUND", "Opportunity not found")
    allowed = {"name", "amount", "currency", "stage", "probability", "age"}
    before = {key: getattr(item, key) for key in allowed if key in payload}
    for key, value in payload.items():
        if key in allowed:
            setattr(item, key, value)
    await audit(session, user, request, "OPPORTUNITY_UPDATED", "Opportunity", item.id, item.name, "Opportunity updated", before, payload)
    await session.commit()
    return await opportunity_detail(item.id, session, user)


@router.get("/tasks")
async def tasks(session: Session, user: Annotated[CurrentUser, Depends(require_permission("task.read"))], account_id: str | None = None) -> list[dict[str, object]]:
    query = select(Task).options(selectinload(Task.account), selectinload(Task.owner)).where(Task.organization_id == user.organization_id)
    if account_id:
        query = query.where(Task.account_id == account_id)
    return [task_json(item) for item in (await session.scalars(query.order_by(Task.due_date))).all()]


@router.get("/tasks/{task_id}")
async def task_detail(task_id: str, session: Session, user: Annotated[CurrentUser, Depends(require_permission("task.read"))]) -> dict[str, object]:
    item = await session.scalar(select(Task).options(selectinload(Task.account), selectinload(Task.owner)).where(Task.id == task_id, Task.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("TASK_NOT_FOUND", "Task not found")
    return task_json(item)


@router.post("/tasks", status_code=201)
async def create_task(payload: TaskInput, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("task.create"))]) -> dict[str, object]:
    await tenant_account(session, user, payload.account_id)
    values = payload.model_dump(exclude={"account_id", "due_date"}, by_alias=False)
    item = Task(id=new_id(), organization_id=user.organization_id, account_id=payload.account_id, due_date=date.fromisoformat(payload.due_date), **values)
    session.add(item)
    await audit(session, user, request, "TASK_CREATED", "Task", item.id, item.title, "Task created", None, {"status": item.status})
    await session.commit()
    return await task_detail(item.id, session, user)


@router.patch("/tasks/{task_id}")
async def patch_task(task_id: str, request: Request, session: Session, user: Annotated[CurrentUser, Depends(require_permission("task.update"))], payload: dict[str, object] = Body(...)) -> dict[str, object]:
    item = await session.scalar(select(Task).where(Task.id == task_id, Task.organization_id == user.organization_id))
    if item is None:
        raise NotFoundError("TASK_NOT_FOUND", "Task not found")
    before = {"status": item.status}
    for key in {"title", "description", "priority", "status", "category"}:
        if key in payload:
            setattr(item, key, payload[key])
    if item.status == "COMPLETED":
        item.completed_at = datetime.now(UTC)
    await audit(session, user, request, "TASK_UPDATED", "Task", item.id, item.title, "Task updated", before, payload)
    await session.commit()
    return await task_detail(item.id, session, user)
