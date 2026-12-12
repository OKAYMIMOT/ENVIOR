"""PR 1 tests: Idea-to-Plan Foundry Run Orchestrator with durable state & memory advisory."""

from __future__ import annotations

from pathlib import Path

from workers.foundry.run_orchestrator import FoundryRunStore, start_foundry_run
from workers.intelligence.durable_memory import DurableEngineeringMemory


def test_start_foundry_run_persists_plan_and_memory_advisory(tmp_path: Path) -> None:
    store = FoundryRunStore(tmp_path / "runs.db")
    mem = DurableEngineeringMemory(tmp_path / "mem.db")
    mem.record_lesson(
        project_name="prior-ops",
        requirement="inventory tracking",
        architecture="fastapi",
        successful_fixes=["use sqlite migrations"],
        environment_requirements={"language": "python"},
        evidence_refs=["run:0"],
        verified=True,
        confidence=0.9,
    )

    catalog = [
        {
            "name": "inventory-core",
            "level": "subsystem",
            "summary": "Inventory tracking API",
            "languages": ["python"],
            "runtime": "python3.12",
            "database": "sqlite",
            "license": "MIT",
            "source_paths": ["inventory/core.py"],
            "provenance": {"commit_sha": "a" * 40},
        }
    ]
    run = start_foundry_run(
        store,
        project_name="field-ops-app",
        idea_prompt="Build an inventory tracking API",
        target_stack={"language": "python", "runtime": "python3.12", "database": "sqlite"},
        catalog=catalog,
        memory=mem,
    )
    assert run["status"] == "planned_awaiting_approval"
    assert len(run["plan"]["selected_candidates"]) >= 1
    assert len(run["memory_advisory"]["recommended_solutions"]) == 1

    # Persists across fresh store instance
    reloaded = FoundryRunStore(tmp_path / "runs.db").get(run["run_id"])
    assert reloaded["run_id"] == run["run_id"]
    assert reloaded["status"] == "planned_awaiting_approval"
