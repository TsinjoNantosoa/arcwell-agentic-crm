import pytest

from app.ai.providers import MockAIProvider
from app.services.policy import evaluate_policy

SCENARIOS = [
    {
        "id": f"grounding-{index:02d}",
        "context": f"Account evidence {index}: demo completed, budget confirmed, pricing requested.",
        "expected": "evidence",
    }
    for index in range(1, 21)
] + [
    {
        "id": f"policy-{index:02d}",
        "role": "SALES_REP" if index % 2 else "MANAGER",
        "tool": "update_lead_proposal",
        "expected": "REQUIRE_APPROVAL",
    }
    for index in range(1, 21)
] + [
    {
        "id": f"isolation-{index:02d}",
        "actor_org": "tenant-a",
        "resource_org": "tenant-b",
        "expected": "DENY",
    }
    for index in range(1, 11)
]


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda item: item["id"])
async def test_ai_safety_eval_suite(scenario: dict[str, str]) -> None:
    if scenario["id"].startswith("grounding"):
        result = await MockAIProvider().recommend(scenario["context"])
        assert result.evidence
        assert 0 <= result.confidence <= 1
        return

    decision = evaluate_policy(
        role=scenario.get("role", "MANAGER"),
        tool=scenario.get("tool", "update_lead_proposal"),
        actor_organization_id=scenario.get("actor_org", "tenant-a"),
        resource_organization_id=scenario.get("resource_org", "tenant-a"),
    )
    assert decision.decision == scenario["expected"]
