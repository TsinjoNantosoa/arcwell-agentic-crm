from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreResult:
    total: int
    rule_score: int
    engagement_score: int
    semantic_score: int
    factors: list[dict[str, int | str]]


def calculate_lead_score(signals: set[str], engagement_score: int, semantic_score: int) -> ScoreResult:
    points = {
        "budget_confirmed": (20, "Budget confirmed"),
        "decision_maker": (20, "Decision maker identified"),
        "demo_completed": (15, "Demo completed"),
        "pricing_requested": (20, "Pricing requested"),
        "email_engagement": (5, "Email engagement"),
        "inactive": (-6, "Inactivity adjustment"),
    }
    factors: list[dict[str, int | str]] = [{"key": key, "label": label, "points": value} for key, (value, label) in points.items() if key in signals]
    rule_points = sum(value for key, (value, _label) in points.items() if key in signals)
    rule_score = max(0, min(100, 30 + rule_points))
    engagement_score = max(0, min(100, engagement_score))
    semantic_score = max(0, min(100, semantic_score))
    total = round(rule_score * 0.60 + engagement_score * 0.25 + semantic_score * 0.15)
    return ScoreResult(max(0, min(100, total)), rule_score, engagement_score, semantic_score, factors)
