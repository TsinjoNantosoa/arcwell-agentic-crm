from decimal import Decimal, InvalidOperation

from app.integrations.crm.dto import CRMAccount, CRMContact, CRMLead, CRMOpportunity, CRMTask, CRMTaskCommand


class SuiteCRMMapper:
    @staticmethod
    def _data(payload: dict[str, object]) -> tuple[str, dict[str, object]]:
        raw = payload.get("data", payload)
        if not isinstance(raw, dict):
            raise ValueError("SuiteCRM response has no data object")
        resource_id = str(raw.get("id", ""))
        attributes = raw.get("attributes", {})
        if not resource_id or not isinstance(attributes, dict):
            raise ValueError("SuiteCRM response is missing id or attributes")
        return resource_id, attributes

    def lead(self, payload: dict[str, object]) -> CRMLead:
        resource_id, values = self._data(payload)
        return CRMLead(id=resource_id, status=str(values.get("status", "")), account_id=self._optional(values.get("account_id")), owner_id=self._optional(values.get("assigned_user_id")), email=self._optional(values.get("email1")))

    def account(self, payload: dict[str, object]) -> CRMAccount:
        resource_id, values = self._data(payload)
        return CRMAccount(id=resource_id, name=str(values.get("name", "")), industry=self._optional(values.get("industry")))

    def opportunity(self, payload: dict[str, object]) -> CRMOpportunity:
        resource_id, values = self._data(payload)
        amount: Decimal | None = None
        if values.get("amount") not in {None, ""}:
            try:
                amount = Decimal(str(values["amount"]))
            except InvalidOperation as exc:
                raise ValueError("SuiteCRM opportunity amount is invalid") from exc
        return CRMOpportunity(id=resource_id, stage=str(values.get("sales_stage", "")), amount=amount, account_id=self._optional(values.get("account_id")))

    def task(self, payload: dict[str, object]) -> CRMTask:
        resource_id, values = self._data(payload)
        return CRMTask(id=resource_id, title=str(values.get("name", "")), status=str(values.get("status", "")))

    def contact(self, payload: dict[str, object]) -> CRMContact:
        resource_id, values = self._data(payload)
        return CRMContact(id=resource_id, first_name=self._optional(values.get("first_name")), last_name=self._optional(values.get("last_name")), email=self._optional(values.get("email1")))

    @staticmethod
    def lead_update(values: dict[str, object]) -> dict[str, object]:
        mapping = {"owner_id": "assigned_user_id", "email": "email1"}
        return {mapping.get(key, key): value for key, value in values.items()}

    @staticmethod
    def opportunity_update(values: dict[str, object]) -> dict[str, object]:
        mapping = {"stage": "sales_stage", "owner_id": "assigned_user_id"}
        return {mapping.get(key, key): value for key, value in values.items()}

    @staticmethod
    def contact_update(values: dict[str, object]) -> dict[str, object]:
        mapping = {"email": "email1"}
        return {mapping.get(key, key): value for key, value in values.items()}

    @staticmethod
    def task_create(command: CRMTaskCommand) -> dict[str, object]:
        return {"name": command.title, "description": command.description, "priority": command.priority, "status": command.status, "date_due": command.due_date.isoformat(), "parent_type": "Accounts", "parent_id": command.account_id, "lead_id": command.lead_id, "assigned_user_id": command.owner_id, "category": command.category}

    @staticmethod
    def _optional(value: object) -> str | None:
        return str(value) if value not in {None, ""} else None
