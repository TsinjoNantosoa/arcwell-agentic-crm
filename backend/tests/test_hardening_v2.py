from pathlib import Path

import pytest

from app.rag.chunking import chunk_sections
from app.rag.embeddings import MockEmbeddingProvider
from app.rag.parsers import TextParser
from app.services.policy import PolicyDecision, evaluate_policy


def test_text_parser_and_chunker_preserve_page_and_are_deterministic(tmp_path: Path) -> None:
    path = tmp_path / "policy.md"
    path.write_text("manager approval is required for exceptional discounts " * 80, encoding="utf-8")
    sections = TextParser().parse(path)
    first = chunk_sections(sections, "checksum", size=40, overlap=10)
    second = chunk_sections(sections, "checksum", size=40, overlap=10)
    assert first == second
    assert len(first) > 1
    assert all(chunk.page == 1 and chunk.text and len(chunk.checksum) == 64 for chunk in first)


@pytest.mark.anyio
async def test_mock_embeddings_are_deterministic_and_normalized() -> None:
    provider = MockEmbeddingProvider()
    first = await provider.embed(["tenant scoped retrieval"])
    second = await provider.embed(["tenant scoped retrieval"])
    assert first.vectors == second.vectors
    assert len(first.vectors[0]) == provider.dimensions
    assert sum(value * value for value in first.vectors[0]) == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("role", "tool", "same_tenant", "expected"),
    [("MANAGER", "get_account", True, PolicyDecision.ALLOW), ("MANAGER", "update_lead_proposal", True, PolicyDecision.REQUIRE_APPROVAL), ("MANAGER", "execute_sql", True, PolicyDecision.DENY), ("MANAGER", "get_account", False, PolicyDecision.DENY)],
)
def test_policy_all_paths(role: str, tool: str, same_tenant: bool, expected: PolicyDecision) -> None:
    result = evaluate_policy(role=role, tool=tool, resource_organization_id="org-a", actor_organization_id="org-a" if same_tenant else "org-b")
    assert result.decision == expected
