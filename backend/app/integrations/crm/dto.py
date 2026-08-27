from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class CRMModel(BaseModel):  # type: ignore[misc]
    model_config = ConfigDict(frozen=True)
    simulated: bool = False


class CRMLead(CRMModel):
    id: str
    status: str
    account_id: str | None = None
    owner_id: str | None = None
    email: str | None = None


class CRMAccount(CRMModel):
    id: str
    name: str
    industry: str | None = None


class CRMOpportunity(CRMModel):
    id: str
    stage: str
    amount: Decimal | None = None
    account_id: str | None = None


class CRMTask(CRMModel):
    id: str
    title: str
    status: str


class CRMContact(CRMModel):
    id: str
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None


class CRMTaskCommand(BaseModel):  # type: ignore[misc]
    account_id: str
    lead_id: str | None = None
    title: str
    description: str = ""
    priority: str = "MEDIUM"
    owner_id: str | None = None
    due_date: date
    status: str = "OPEN"
    category: str = "Sales"
