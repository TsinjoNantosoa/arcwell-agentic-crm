from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.crm.connector import CRMConflictError, CRMConnector, get_crm_connector


class CRMApplicationService:
    def __init__(self, session: AsyncSession, organization_id: str, request_id: str, correlation_id: str, connector: CRMConnector | None = None) -> None:
        self.connector = connector or get_crm_connector(session, organization_id, request_id, correlation_id)
        self.request_id = request_id
        self.correlation_id = correlation_id

    async def update_lead_status(self, lead_id: str, expected_status: str, new_status: str) -> dict[str, object]:
        current = await self.connector.get_lead(lead_id)
        current_status = current.get("status")
        attributes = current.get("attributes")
        if current_status is None and isinstance(attributes, dict):
            current_status = attributes.get("status")
        if current_status not in {expected_status, "SIMULATED"}:
            raise CRMConflictError("Lead status changed after the proposal was created")
        return await self.connector.update_lead(lead_id, {"status": new_status}, f"{self.request_id}:lead:{lead_id}:status")

    async def update_opportunity_stage(self, opportunity_id: str, expected_stage: str, new_stage: str) -> dict[str, object]:
        current = await self.connector.get_opportunity(opportunity_id)
        current_stage = current.get("stage")
        attributes = current.get("attributes")
        if current_stage is None and isinstance(attributes, dict):
            current_stage = attributes.get("sales_stage")
        if current_stage not in {expected_stage, "SIMULATED"}:
            raise CRMConflictError("Opportunity stage changed after the proposal was created")
        return await self.connector.update_opportunity(opportunity_id, {"stage": new_stage}, f"{self.request_id}:opportunity:{opportunity_id}:stage")

    async def create_task(self, *, account_id: str, lead_id: str | None, title: str, owner_id: str | None, due_date: date) -> dict[str, object]:
        return await self.connector.create_task(
            {"account_id": account_id, "lead_id": lead_id, "title": title, "description": "Approved AI proposal", "priority": "HIGH", "owner_id": owner_id, "due_date": due_date, "status": "OPEN", "category": "AI follow-up"},
            f"{self.request_id}:task:{lead_id or account_id}:{title}",
        )

    async def create_task_for_lead(self, *, lead_id: str, title: str, due_date: date) -> dict[str, object]:
        lead = await self.connector.get_lead(lead_id)
        raw_attributes = lead.get("attributes")
        attributes: dict[str, object] = raw_attributes if isinstance(raw_attributes, dict) else {}
        account_id = lead.get("account_id") or attributes.get("account_id")
        if not account_id:
            # SuiteCRM relationships may be omitted from a minimal response. The
            # lead remains the aggregate identifier for providers that support it.
            account_id = lead_id
        owner_id = lead.get("owner_id") or attributes.get("assigned_user_id")
        return await self.create_task(
            account_id=str(account_id),
            lead_id=lead_id,
            title=title,
            owner_id=str(owner_id) if owner_id else None,
            due_date=due_date,
        )

    async def update_contact(self, contact_id: str, values: dict[str, object]) -> dict[str, object]:
        return await self.connector.update_contact(contact_id, values, f"{self.request_id}:contact:{contact_id}")
