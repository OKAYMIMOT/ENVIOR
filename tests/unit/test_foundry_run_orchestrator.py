"""PR 1 tests: Idea-to-Plan Foundry Run Orchestrator with durable state & memory advisory."""

from __future__ import annotations

from pathlib import Path

from workers.foundry.run_orchestrator import (
    FoundryRunStore,
    approve_and_assemble_run,
    start_foundry_run,
)
from workers.foundry.source_resolver import resolve_capability_source
from workers.intelligence.durable_memory import DurableEngineeringMemory


def test_start_foundry_run_persists_plan_and_memory_advisory(tmp_path: Path) -> None:
    store = FoundryRunStore(tmp_path / "runs.db")
    mem = DurableEngineeringMemory(tmp_path / "mem.db")
    mem.record_lesson(
        project_name="prior-ops",
        requirement="item inventory tracking",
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


def test_approve_and_assemble_run_verifies_in_sandbox(tmp_path: Path) -> None:
    store = FoundryRunStore(tmp_path / "runs.db")
    run = start_foundry_run(
        store,
        project_name="ops-demo",
        idea_prompt="Build an inventory API",
        target_stack={"language": "python", "runtime": "python3.12"},
        catalog=[],
    )

    r1 = tmp_path / "r1"
    r1.mkdir()
    (r1 / "LICENSE").write_text("MIT", encoding="utf-8")
    (r1 / "a.py").write_text("def val(): return 42\n", encoding="utf-8")
    r2 = tmp_path / "r2"
    r2.mkdir()
    (r2 / "LICENSE").write_text("MIT", encoding="utf-8")
    (r2 / "b.py").write_text("def tag(): return 'ok'\n", encoding="utf-8")

    b1 = resolve_capability_source(
        capability_name="mod-a",
        repo_root=r1,
        repo_url="https://github.com/org/r1",
        expected_commit="a" * 40,
        source_paths=["a.py"],
    )
    b2 = resolve_capability_source(
        capability_name="mod-b",
        repo_root=r2,
        repo_url="https://github.com/org/r2",
        expected_commit="b" * 40,
        source_paths=["b.py"],
    )

    assembled = approve_and_assemble_run(
        store,
        run["run_id"],
        approved_by="miles",
        bundles=[b1, b2],
        output_root=tmp_path / "out",
        app_module_code=(
            "from fastapi import FastAPI\n"
            "from reused.mod_a.a import val\n"
            "from reused.mod_b.b import tag\n"
            "app = FastAPI()\n"
            "@app.get('/health')\n"
            "def h(): return {'v': val(), 't': tag()}\n"
        ),
        e2e_test_code=(
            "from fastapi.testclient import TestClient\n"
            "from app.main import app\n"
            "def test_h(): assert TestClient(app).get('/health').json() == {'v': 42, 't': 'ok'}\n"
        ),
    )
    assert assembled["status"] == "assembled_verified"
    assert assembled["approved_by"] == "miles"
    assert assembled["assembly"]["tests_passed"] is True
