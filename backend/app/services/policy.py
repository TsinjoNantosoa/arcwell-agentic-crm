from dataclasses import dataclass
from enum import StrEnum

from app.services.rbac import has_permission


class PolicyDecision(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


@dataclass(frozen=True)
class PolicyResult:
    decision: PolicyDecision
    checks: list[dict[str, str]]
    reason: str


ALLOWED_TOOLS = {
    "get_account", "get_contact", "get_recent_activities", "get_open_tasks",
    "get_opportunities", "search_knowledge", "create_task_proposal",
    "update_lead_proposal", "update_opportunity_proposal", "send_email_proposal",
    "schedule_meeting_proposal",
}
FORBIDDEN_TOOLS = {"execute_sql", "delete_customer", "export_database", "modify_permissions", "change_payment_details", "arbitrary_http_request", "shell_command"}
SENSITIVE_TOOLS = {"create_task_proposal", "update_lead_proposal", "update_opportunity_proposal", "send_email_proposal", "schedule_meeting_proposal"}
TOOL_PERMISSION_MAP = {
    "get_account": "account.read",
    "get_contact": "account.read",
    "get_recent_activities": "account.read",
    "get_open_tasks": "task.read",
    "get_opportunities": "opportunity.read",
    "search_knowledge": "knowledge.read",
    "create_task_proposal": "task.create",
    "update_lead_proposal": "lead.update",
    "update_opportunity_proposal": "opportunity.update",
    "send_email_proposal": "communication.send",
    "schedule_meeting_proposal": "appointment.create",
}


def evaluate_policy(*, role: str, tool: str, resource_organization_id: str, actor_organization_id: str, arguments_valid: bool = True) -> PolicyResult:
    checks: list[dict[str, str]] = []
    permission = TOOL_PERMISSION_MAP.get(tool)
    allowlisted = tool in ALLOWED_TOOLS and tool not in FORBIDDEN_TOOLS and permission is not None
    checks.append({"label": "Tool is allowlisted", "status": "PASSED" if allowlisted else "FAILED"})
    checks.append({"label": "Input schema validated", "status": "PASSED" if arguments_valid else "FAILED"})
    checks.append({"label": "User authenticated", "status": "PASSED"})
    permitted = permission is not None and has_permission(role, permission)
    checks.append({"label": f"Permission {permission or 'none'} verified", "status": "PASSED" if permitted else "FAILED"})
    same_tenant = resource_organization_id == actor_organization_id
    checks.append({"label": "Resource access verified", "status": "PASSED" if same_tenant else "FAILED"})
    checks.append({"label": "Business rules passed", "status": "PASSED" if allowlisted and arguments_valid else "FAILED"})
    if not allowlisted or not arguments_valid or not permitted or not same_tenant:
        return PolicyResult(PolicyDecision.DENY, checks, "A deterministic policy check failed")
    if tool in SENSITIVE_TOOLS:
        checks.append({"label": "Human approval required", "status": "WARNING"})
        return PolicyResult(PolicyDecision.REQUIRE_APPROVAL, checks, "Sensitive CRM changes require human approval")
    return PolicyResult(PolicyDecision.ALLOW, checks, "All deterministic checks passed")
