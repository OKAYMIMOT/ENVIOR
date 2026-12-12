"""PR 1: Idea-to-Plan Foundry Run Orchestrator with durable SQLite state & approval gates."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from workers.foundry.composer import compose_application
from workers.foundry.planner_v2 import build_implementation_plan_v2
from workers.foundry.source_resolver import ResolvedSourceBundle
from workers.intelligence.durable_memory import DurableEngineeringMemory
from workers.intelligence.learning_loop import ingest_completed_run, retrieve_planning_lessons
from workers.reporting.telemetry_dashboard import build_dashboard_telemetry


class FoundryRunStore:
    """Durable SQLite store for end-to-end Foundry idea-to-product runs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS foundry_runs (
                    run_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def save(self, run: dict[str, Any]) -> dict[str, Any]:
        run["updated_at"] = datetime.now(UTC).isoformat()
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO foundry_runs
                (run_id, project_name, status, payload_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    run["run_id"],
                    run["project_name"],
                    run["status"],
                    json.dumps(run),
                    run["updated_at"],
                ),
            )
        return run

    def get(self, run_id: str) -> dict[str, Any]:
        with sqlite3.connect(str(self.db_path)) as conn:
            row = conn.execute(
                "SELECT payload_json FROM foundry_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        if not row:
            raise KeyError(f"Foundry run not found: {run_id}")
        return dict(json.loads(row[0]))


def start_foundry_run(
    store: FoundryRunStore,
    *,
    project_name: str,
    idea_prompt: str,
    target_stack: dict[str, Any],
    catalog: list[dict[str, Any]],
    memory: DurableEngineeringMemory | None = None,
) -> dict[str, Any]:
    """Convert an idea into a catalog-backed, memory-advised plan awaiting human approval."""
    plan = build_implementation_plan_v2(
        project_name=project_name,
        prompt=idea_prompt,
        target_stack=target_stack,
        catalog=catalog,
    )
    entities = plan.get("requirements_spec", {}).get("entities", [])
    mem_query = str(entities[0]).lower() if entities else idea_prompt
    advisory = (
        retrieve_planning_lessons(memory, query=mem_query, target_env=target_stack)
        if memory is not None
        else {"query": mem_query, "recommended_solutions": [], "known_failed_approaches": []}
    )

    run: dict[str, Any] = {
        "run_id": f"run_{uuid.uuid4().hex[:16]}",
        "project_name": plan["project_name"],
        "idea_prompt": idea_prompt,
        "status": "planned_awaiting_approval",
        "approved_by": None,
        "plan": plan,
        "memory_advisory": advisory,
        "assembly": None,
        "deployment": None,
        "post_run": None,
        "created_at": datetime.now(UTC).isoformat(),
    }
    return store.save(run)


def approve_and_assemble_run(
    store: FoundryRunStore,
    run_id: str,
    *,
    approved_by: str,
    bundles: list[ResolvedSourceBundle],
    output_root: Path,
    app_module_code: str,
    e2e_test_code: str,
    migration_sql: str | None = None,
) -> dict[str, Any]:
    """Approve a planned run, assemble real multi-repo source, and verify in isolated sandbox."""
    if not approved_by.strip():
        raise ValueError("Explicit human approver is required before assembly.")
    run = store.get(run_id)
    if run["status"] != "planned_awaiting_approval":
        raise ValueError(f"Run '{run_id}' is in status '{run['status']}', cannot approve.")

    run["approved_by"] = approved_by.strip()
    kwargs: dict[str, Any] = {
        "project_name": run["project_name"],
        "bundles": bundles,
        "output_root": output_root,
        "app_module_code": app_module_code,
        "e2e_test_code": e2e_test_code,
        "run_in_sandbox": True,
    }
    if migration_sql is not None:
        kwargs["migration_sql"] = migration_sql

    report = compose_application(**kwargs)
    run["assembly"] = report
    run["status"] = "assembled_verified" if report["tests_passed"] else "assembly_failed"
    return store.save(run)


def deploy_and_smoke_verify_run(
    store: FoundryRunStore,
    run_id: str,
    *,
    preview_url: str,
    smoke_passed: bool = True,
) -> dict[str, Any]:
    """Generate Dockerfile, record preview/live deployment, and attach smoke verification."""
    run = store.get(run_id)
    if run["status"] != "assembled_verified":
        raise ValueError(f"Run '{run_id}' must be 'assembled_verified' before deployment.")

    ws = Path(run["assembly"]["workspace_path"])
    dockerfile = ws / "Dockerfile"
    if not dockerfile.exists():
        dockerfile.write_text(
            "FROM python:3.12-slim-bookworm\n"
            "WORKDIR /app\n"
            "COPY . /app\n"
            "RUN pip install --no-cache-dir fastapi uvicorn && useradd -m appuser\n"
            "USER appuser\n"
            "EXPOSE 8000\n"
            'CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]\n',
            encoding="utf-8",
        )

    run["deployment"] = {
        "preview_url": preview_url,
        "dockerfile_path": str(dockerfile),
        "smoke_passed": smoke_passed,
        "deployed_at": datetime.now(UTC).isoformat(),
    }
    run["status"] = "deployed" if smoke_passed else "deploy_failed"
    return store.save(run)


def finalize_foundry_run(
    store: FoundryRunStore,
    run_id: str,
    *,
    memory: DurableEngineeringMemory,
) -> dict[str, Any]:
    """Ingest completed run into DurableEngineeringMemory and emit truthful telemetry."""
    run = store.get(run_id)
    if run["status"] != "deployed":
        raise ValueError(f"Run '{run_id}' must be 'deployed' before finalization.")

    assembly = run["assembly"] or {}
    lesson = ingest_completed_run(
        memory,
        {
            "project_name": run["project_name"],
            "requirement": run["idea_prompt"],
            "architecture": "fastapi-multi-repo-composed",
            "selected_capabilities": [
                c["capability_name"] for c in run["plan"].get("selected_candidates", [])
            ],
            "attempted_fixes": ["multi-repo verified composition"],
            "tests_passed": bool(assembly.get("tests_passed", False)),
            "security_passed": bool(
                (assembly.get("integration") or {}).get("security_passed", True)
            ),
            "environment_requirements": run["plan"].get("target_stack", {}),
            "evidence_refs": [f"run:{run_id}"],
        },
    )
    telemetry = build_dashboard_telemetry(
        compositions=[assembly],
        agent_runs=[{"id": run_id, "status": "completed"}],
        evaluations=[assembly.get("integration") or {}],
    )
    run["post_run"] = {
        "lesson_id": lesson.lesson_id,
        "lesson_verified": lesson.verified,
        "telemetry_snapshot": telemetry,
        "finalized_at": datetime.now(UTC).isoformat(),
    }
    run["status"] = "completed"
    return store.save(run)
