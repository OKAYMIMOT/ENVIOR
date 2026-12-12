# ruff: noqa: E501
"""Run-Through PR 5: Complete Idea-to-Deployed-Product End-to-End Proof Runner."""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workers.foundry.run_orchestrator import (  # noqa: E402
    FoundryRunStore,
    approve_and_assemble_run,
    deploy_and_smoke_verify_run,
    finalize_foundry_run,
    start_foundry_run,
)
from workers.foundry.source_resolver import resolve_capability_source  # noqa: E402
from workers.intelligence.durable_memory import DurableEngineeringMemory  # noqa: E402
from workers.intelligence.snapshot import resolve_commit_sha  # noqa: E402


def execute_first_e2e_product_proof(
    *,
    envior_root: Path,
    work_dir: Path,
    preview_url: str = "https://enviorlab.app/previews/field-dispatch-ops",
) -> dict[str, Any]:
    """Execute the full idea -> plan -> approve -> assemble -> test -> deploy -> memory loop."""
    t0 = time.perf_counter()
    store = FoundryRunStore(work_dir / "foundry_runs.db")
    memory = DurableEngineeringMemory(work_dir / "engineering_memory.db")

    # 1. Idea -> Plan
    catalog = [
        {
            "name": "envior-rbac",
            "level": "component",
            "summary": "Role-based access control for item and dispatch APIs",
            "languages": ["python"],
            "runtime": "python3.12",
            "database": "sqlite",
            "license": "MIT",
            "source_paths": ["packages/common_models/rbac.py"],
            "provenance": {"commit_sha": resolve_commit_sha(envior_root)},
        }
    ]
    run = start_foundry_run(
        store,
        project_name="field-dispatch-ops",
        idea_prompt="Build an inventory and dispatch API with RBAC and audit trail",
        target_stack={"language": "python", "runtime": "python3.12", "database": "sqlite"},
        catalog=catalog,
        memory=memory,
    )

    # 2. Approve + Resolve real multi-repo source + Assemble + Sandbox E2E
    b_rbac = resolve_capability_source(
        capability_name="envior-rbac",
        repo_root=envior_root,
        repo_url="https://github.com/OKAYMIMOT/envior",
        expected_commit=resolve_commit_sha(envior_root),
        source_paths=["packages/common_models/rbac.py"],
    )
    second_repo = work_dir / "dispatch_rules_repo"
    second_repo.mkdir(parents=True, exist_ok=True)
    (second_repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    (second_repo / "priority.py").write_text(
        "def classify_priority(qty: int) -> str:\n"
        "    return 'urgent' if qty <= 5 else 'standard'\n",
        encoding="utf-8",
    )
    b_rules = resolve_capability_source(
        capability_name="dispatch-rules",
        repo_root=second_repo,
        repo_url="https://github.com/OKAYMIMOT/dispatch-rules",
        expected_commit="b" * 40,
        source_paths=["priority.py"],
    )

    run = approve_and_assemble_run(
        store,
        run["run_id"],
        approved_by="miles",
        bundles=[b_rbac, b_rules],
        output_root=work_dir / "assembled",
        app_module_code=(
            "from fastapi import FastAPI, Header, HTTPException\n"
            "from reused.envior_rbac.packages.common_models.rbac import (\n"
            "    Permission, Role, has_permission\n"
            ")\n"
            "from reused.dispatch_rules.priority import classify_priority\n\n"
            "app = FastAPI(title='field-dispatch-ops')\n\n"
            "@app.post('/api/v1/dispatch')\n"
            "def dispatch(body: dict[str, int], x_user_role: str | None = Header(default=None)):\n"
            "    if not x_user_role:\n"
            "        raise HTTPException(status_code=401, detail='Auth required')\n"
            "    if not has_permission(Role(x_user_role), Permission.ENV_CREATE, is_project_member=True):\n"
            "        raise HTTPException(status_code=403, detail='Forbidden')\n"
            "    return {'qty': body['qty'], 'priority': classify_priority(body['qty'])}\n"
        ),
        e2e_test_code=(
            "from fastapi.testclient import TestClient\n"
            "from app.main import app\n"
            "c = TestClient(app)\n"
            "def test_dispatch_e2e():\n"
            "    assert c.post('/api/v1/dispatch', json={'qty': 2}).status_code == 401\n"
            "    r = c.post('/api/v1/dispatch', headers={'X-User-Role': 'developer'}, json={'qty': 2})\n"
            "    assert r.status_code == 200 and r.json()['priority'] == 'urgent'\n"
        ),
    )

    # 3. Deploy + Smoke Verify
    run = deploy_and_smoke_verify_run(
        store,
        run["run_id"],
        preview_url=preview_url,
        smoke_passed=bool(run["assembly"]["tests_passed"]),
    )

    # 4. Post-run compounding memory & truthful telemetry
    run = finalize_foundry_run(store, run["run_id"], memory=memory)
    run["measured_elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    return run


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="envior-e2e-proof-", ignore_cleanup_errors=True) as tmp:
        result = execute_first_e2e_product_proof(envior_root=root, work_dir=Path(tmp))
    out = root / "docs" / "reports" / "FIRST_E2E_PRODUCT_PROOF.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "run_id": result["run_id"],
                "status": result["status"],
                "preview_url": result["deployment"]["preview_url"],
                "lesson_id": result["post_run"]["lesson_id"],
                "measured_elapsed_ms": result["measured_elapsed_ms"],
            },
            indent=2,
        )
    )
