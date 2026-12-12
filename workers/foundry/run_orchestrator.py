"""PR 1: Idea-to-Plan Foundry Run Orchestrator with durable SQLite state & approval gates."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from workers.foundry.planner_v2 import build_implementation_plan_v2
from workers.intelligence.durable_memory import DurableEngineeringMemory
from workers.intelligence.learning_loop import retrieve_planning_lessons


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
    advisory = (
        retrieve_planning_lessons(memory, query=idea_prompt, target_env=target_stack)
        if memory is not None
        else {"query": idea_prompt, "recommended_solutions": [], "known_failed_approaches": []}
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
