from app.services.policy import PolicyDecision, evaluate_policy
from app.services.scoring import calculate_lead_score


def test_policy_requires_approval_for_sensitive_tool() -> None:
    result = evaluate_policy(role="MANAGER", tool="update_lead_proposal", resource_organization_id="org-1", actor_organization_id="org-1")
    assert result.decision == PolicyDecision.REQUIRE_APPROVAL
    assert any(check["label"] == "Human approval required" for check in result.checks)


def test_policy_denies_forbidden_tool_and_cross_tenant() -> None:
    forbidden = evaluate_policy(role="ADMIN", tool="execute_sql", resource_organization_id="org-1", actor_organization_id="org-1")
    cross_tenant = evaluate_policy(role="MANAGER", tool="create_task_proposal", resource_organization_id="org-2", actor_organization_id="org-1")
    assert forbidden.decision == PolicyDecision.DENY
    assert cross_tenant.decision == PolicyDecision.DENY


def test_hybrid_score_is_bounded_and_explainable() -> None:
    result = calculate_lead_score({"budget_confirmed", "decision_maker", "demo_completed", "pricing_requested", "email_engagement", "inactive"}, 81, 76)
    assert 0 <= result.total <= 100
    assert result.rule_score == 100
    assert any(factor["points"] == -6 for factor in result.factors)
