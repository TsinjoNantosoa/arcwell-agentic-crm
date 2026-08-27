from collections.abc import Awaitable, Callable

from fastapi import Depends

from app.api.dependencies import CurrentUser, get_current_user
from app.core.exceptions import ForbiddenError

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "ADMIN": {"*"},
    "MANAGER": {
        "lead.read", "lead.create", "lead.update", "account.read", "account.update",
        "opportunity.read", "opportunity.update", "task.read", "task.create", "task.update",
        "call.read", "ai.summary", "ai.recommendation", "ai.draft", "approval.read",
        "approval.approve", "knowledge.read", "knowledge.write", "automation.read",
        "automation.retry", "audit.read", "monitoring.read",
        "communication.send", "appointment.create",
        "integration.manage",
    },
    "SALES_REP": {
        "lead.read", "lead.create", "lead.update", "account.read", "opportunity.read",
        "task.read", "task.create", "task.update", "call.read", "ai.summary",
        "ai.recommendation", "ai.draft", "approval.read", "knowledge.read", "automation.read",
        "communication.send", "appointment.create",
    },
}


def has_permission(role: str, permission: str) -> bool:
    permissions = ROLE_PERMISSIONS.get(role, set())
    return "*" in permissions or permission in permissions


def require_permission(permission: str) -> Callable[..., Awaitable[CurrentUser]]:
    async def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not has_permission(user.role, permission):
            raise ForbiddenError("PERMISSION_DENIED", f"Permission {permission} is required")
        return user

    return dependency
