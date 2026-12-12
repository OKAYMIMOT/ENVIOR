"""Tests for Workspace Assembler and Isolated Integration Harness."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from workers.foundry.planner import build_composition_manifest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_assemble_workspace_and_run_integration_harness(tmp_path: Path) -> None:
    manifest = build_composition_manifest(
        project_name="demo-composed",
        requirements="Build an inventory API",
        target_stack={"language": "python", "database": "postgres"},
        candidates=[
            {
                "name": "sqlite-reporter",
                "languages": ["python"],
                "database": "sqlite",
                "license": "MIT",
                "maturity": "L3",
                "source_commit": "abc123",
            }
        ],
    )

    client = TestClient(app)
    resp = client.post(
        "/api/v1/compositions/assemble",
        json={"manifest": manifest, "output_root": str(tmp_path), "run_harness": True},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "sqlite-reporter" in body["copied_capabilities"]
    assert body["generated_adapters"] == ["adapters/db_adapter_sqlite_to_postgres.py"]
    assert body["integration"]["tests_passed"] is True
    assert body["integration"]["ready_for_promotion"] is True
