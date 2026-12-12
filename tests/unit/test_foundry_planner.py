"""Phase 7-8 tests: Reuse-first Project Planner & Composition Manifest."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_composition_plan_reuse_vs_reject() -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/v1/compositions/plan",
        headers={"X-User-Role": "platform_admin"},
        json={
            "project_name": "inventory-ops",
            "requirements": "Multi-tenant inventory API with auth and reporting",
            "target_stack": {"language": "python", "database": "postgres"},
            "candidates": [
                {
                    "name": "jwt-auth",
                    "languages": ["python"],
                    "database": "postgres",
                    "license": "MIT",
                    "maturity": "L4",
                    "source_commit": "aaa111",
                },
                {
                    "name": "sqlite-reporter",
                    "languages": ["python"],
                    "database": "sqlite",
                    "license": "MIT",
                    "maturity": "L3",
                    "source_commit": "bbb222",
                },
                {
                    "name": "agpl-blocker",
                    "languages": ["python"],
                    "license": "AGPL-3.0",
                    "maturity": "L5",
                    "source_commit": "ccc333",
                },
            ],
        },
    )
    assert resp.status_code == 200
    manifest = resp.json()
    modes = {d["capability_name"]: d["reuse_mode"] for d in manifest["reuse_decisions"]}
    assert modes["jwt-auth"] == "reuse_unchanged"
    assert modes["sqlite-reporter"] == "adapter"
    assert modes["agpl-blocker"] == "reject"
    assert "db-adapter:sqlite-to-postgres" in manifest["required_adapters"]
    assert manifest["evidence_gate"]["human_approval_required"] is True
