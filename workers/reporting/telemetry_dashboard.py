"""Phase 5 PR Y: Truthful 10-section Developer Dashboard telemetry builder."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

DASHBOARD_SECTIONS: tuple[str, ...] = (
    "overview",
    "repositories",
    "software_dna",
    "capability_library",
    "foundry",
    "agent_runs",
    "workspaces",
    "evaluations",
    "models",
    "settings",
)


def build_dashboard_telemetry(
    *,
    repositories: list[dict[str, Any]] | None = None,
    dna_records: list[dict[str, Any]] | None = None,
    capabilities: list[dict[str, Any]] | None = None,
    compositions: list[dict[str, Any]] | None = None,
    agent_runs: list[dict[str, Any]] | None = None,
    workspaces: list[dict[str, Any]] | None = None,
    evaluations: list[dict[str, Any]] | None = None,
    model_history: list[dict[str, Any]] | None = None,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble a truthful 10-section dashboard payload without fabricating any activity."""
    repos = list(repositories or [])
    dnas = list(dna_records or [])
    caps = list(capabilities or [])
    comps = list(compositions or [])
    runs = list(agent_runs or [])
    ws_list = list(workspaces or [])
    evals = list(evaluations or [])
    models = list(model_history or [])

    active_runs = [r for r in runs if r.get("status") in {"queued", "running"}]
    total_cost = round(sum(float(m.get("cost_usd", 0.0)) for m in models), 6)

    return {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "fabricated_data": False,
        "sections": {
            "overview": {
                "repository_count": len(repos),
                "capability_count": len(caps),
                "composition_count": len(comps),
                "active_agent_runs": len(active_runs),
                "status": "active" if active_runs else "idle",
            },
            "repositories": {
                "items": repos,
                "revisions": [
                    {"repo": r.get("name", ""), "commit_sha": r.get("commit_sha", "unversioned")}
                    for r in repos
                ],
            },
            "software_dna": {
                "items": dnas,
                "coverage_recorded": sum(1 for d in dnas if "coverage" in d),
            },
            "capability_library": {
                "items": caps,
                "verified_count": sum(1 for c in caps if c.get("maturity") in {"L3", "L4", "L5"}),
            },
            "foundry": {
                "compositions": comps,
            },
            "agent_runs": {
                "items": runs,
                "active_count": len(active_runs),
            },
            "workspaces": {
                "items": ws_list,
            },
            "evaluations": {
                "items": evals,
                "passed_count": sum(1 for e in evals if e.get("tests_passed") is True),
            },
            "models": {
                "calls_recorded": len(models),
                "total_cost_usd": total_cost,
                "history": models,
            },
            "settings": dict(settings or {}),
        },
    }
