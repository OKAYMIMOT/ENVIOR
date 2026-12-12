"""Phase 3 PR R tests: Planner v2 catalog retrieval, compatibility, and reuse vs new dev."""

from __future__ import annotations

from workers.foundry.planner_v2 import build_implementation_plan_v2


def test_planner_v2_retrieves_from_catalog_and_explains_reuse_vs_new_dev() -> None:
    catalog = [
        {
            "name": "inventory-items",
            "level": "subsystem",
            "summary": "Inventory item management API",
            "languages": ["python"],
            "runtime": "python3.12",
            "database": "sqlite",
            "license": "MIT",
            "source_paths": ["inventory/items.py"],
            "provenance": {"commit_sha": "a" * 40},
        }
    ]
    plan = build_implementation_plan_v2(
        project_name="ops-platform",
        prompt="Build an inventory and reporting platform",
        target_stack={"language": "python", "runtime": "python3.12", "database": "postgres"},
        catalog=catalog,
    )

    assert len(plan["selected_candidates"]) >= 1
    assert "db-adapter:sqlite-to-postgres" in plan["required_adaptations"]
    # Selecting a capability never automatically marks a requirement complete
    for cov in plan["requirement_coverage"]:
        assert cov["status"] != "complete"
    assert plan["approval_checkpoints"][0]["required"] is True
