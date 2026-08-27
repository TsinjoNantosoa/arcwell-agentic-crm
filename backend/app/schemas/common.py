import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    return re.sub(r"_([a-zA-Z])", lambda match: match.group(1).upper(), value)


class APIModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True, serialize_by_alias=True)


class LoginInput(APIModel):
    email: str
    password: str = Field(min_length=6, max_length=256)


class UserOutput(APIModel):
    id: str
    name: str
    email: str
    role: Literal["ADMIN", "MANAGER", "SALES_REP"]


class LoginOutput(APIModel):
    user: UserOutput
    access_token: str
    expires_in: int


class RejectInput(APIModel):
    reason: str = Field(min_length=3, max_length=1000)


class AssistantInput(APIModel):
    message: str = Field(min_length=1, max_length=8000)
    account_id: str | None = None


class LeadInput(APIModel):
    first_name: str
    last_name: str
    email: str
    phone: str = ""
    company_id: str
    job_title: str = ""
    source: str = "Website"
    status: str = "NEW"
    score: int = Field(default=50, ge=0, le=100)
    owner_id: str | None = None
    location: str = ""


class LeadPatch(APIModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    job_title: str | None = None
    status: str | None = None
    score: int | None = Field(default=None, ge=0, le=100)
    owner_id: str | None = None


class AccountInput(APIModel):
    name: str
    industry: str = "Unknown"
    website: str = ""
    location: str = ""
    employees: int = 0
    status: str = "Prospect"
    owner_id: str | None = None
    description: str = ""


class ContactInput(APIModel):
    account_id: str
    first_name: str
    last_name: str
    job_title: str = ""
    email: str
    phone: str = ""
    is_primary: bool = False


class ActivityInput(APIModel):
    account_id: str | None = None
    lead_id: str | None = None
    opportunity_id: str | None = None
    type: str
    title: str
    description: str


class TaskInput(APIModel):
    account_id: str
    lead_id: str | None = None
    title: str
    description: str = ""
    priority: str = "MEDIUM"
    owner_id: str | None = None
    due_date: str
    status: str = "OPEN"
    category: str = "Sales"


class OpportunityInput(APIModel):
    account_id: str
    name: str
    amount: float
    currency: str = "USD"
    stage: str = "NEW"
    probability: int = Field(ge=0, le=100)
    expected_close: str
    owner_id: str | None = None
    age: int = 0


class PolicyCheckOutput(APIModel):
    label: str
    status: Literal["PASSED", "WARNING", "FAILED"]
    detail: str | None = None


class NextActionOutput(APIModel):
    action: str
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"]
    reason: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[str]


class EmailDraftOutput(APIModel):
    subject: str
    body: str


class CRMActionProposalOutput(APIModel):
    tool_name: Literal["create_task_proposal", "update_lead_proposal", "update_opportunity_proposal", "send_email_proposal", "schedule_meeting_proposal"]
    resource_type: str
    resource_id: str
    current_value: str
    proposed_value: str
    arguments: dict[str, object]
    reason: str
    confidence: float = Field(ge=0, le=1)
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"


class AccountAIOutput(APIModel):
    summary: str
    recommendation: NextActionOutput
    email_draft: EmailDraftOutput | None = None
    proposed_actions: list[CRMActionProposalOutput] = Field(default_factory=list)


class CallAnalysisOutput(APIModel):
    summary: str
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE"]
    intent: Literal["HIGH", "MEDIUM", "LOW"]
    objections: list[str]
    follow_up_required: bool
    recommended_action: str
    quality: dict[str, int]
    confidence: float = Field(ge=0, le=1)
    proposed_actions: list[dict[str, str]]
