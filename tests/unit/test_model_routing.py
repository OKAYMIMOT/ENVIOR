"""Phase 5 PR W tests: 4-tier model routing, secret redaction, budgets, caching, benchmarks."""

from __future__ import annotations

import pytest

from workers.intelligence.model_routing import (
    ALLOWED_PLANNING_MODEL,
    ALLOWED_TASK_MODEL,
    RoutingBudget,
    TieredModelRouter,
    benchmark_local_model,
    select_allowed_model,
    validate_remote_model,
)


def test_four_tier_routing_redaction_caching_and_budgets() -> None:
    seen_prompts: list[str] = []

    def _local(p: str) -> str:
        seen_prompts.append(p)
        return f"local:{len(p)}"

    def _advanced(p: str) -> str:
        seen_prompts.append(p)
        return f"advanced:{len(p)}"

    bench = benchmark_local_model("qwen2.5-7b", _local, hardware="ryzen-ai-7")
    assert bench.recommended is True

    router = TieredModelRouter(
        local_provider=_local,
        advanced_provider=_advanced,
        budget=RoutingBudget(max_calls=2, max_cost_usd=0.5),
        local_benchmark=bench,
    )

    # Tier 1 & 2 do NOT require LLM calls
    r1 = router.route(task_type="search", prompt="find billing", deterministic_fn=lambda: ["hit"])
    assert r1["tier"] == "indexed_retrieval"
    assert r1["cost_usd"] == 0.0
    assert r1["output"] == ["hit"]

    r2 = router.route(
        task_type="ast_parse", prompt="parse", deterministic_fn=lambda: {"symbols": 3}
    )
    assert r2["tier"] == "deterministic_analysis"
    assert r2["cost_usd"] == 0.0

    # Tier 3 local intelligence + secret redaction + cache hit
    r3 = router.route(task_type="summarize", prompt="token=supersecret123 summarize this")
    assert r3["tier"] == "local_intelligence"
    assert r3["redacted"] is True
    assert "supersecret123" not in seen_prompts[-1]

    r3_cached = router.route(task_type="summarize", prompt="token=supersecret123 summarize this")
    assert r3_cached["cached"] is True

    # Tier 4 advanced reasoning + budget enforcement
    r4 = router.route(task_type="architecture", prompt="design multi-tenant billing")
    assert r4["tier"] == "advanced_reasoning"
    assert r4["model"] == ALLOWED_PLANNING_MODEL
    r5 = router.route(task_type="repair", prompt="fix another bug")
    assert r5["status"] == "budget_exceeded"


def test_strict_model_policy_neon_low_and_hydrogen_low_only() -> None:
    assert select_allowed_model("planning", tier="advanced_reasoning") == ALLOWED_PLANNING_MODEL
    assert select_allowed_model("repair", tier="advanced_reasoning") == ALLOWED_TASK_MODEL
    assert select_allowed_model("summarize", tier="local_intelligence") == "local-ollama"
    assert validate_remote_model("gemini-neon-low") == "gemini-neon-low"
    assert validate_remote_model("gemini-hydrogen-low") == "gemini-hydrogen-low"
    with pytest.raises(ValueError, match="not allowed"):
        validate_remote_model("gpt-4o")
