"""Tests for Real FastAPI Workspace Assembler and Bounded Repair Loop."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from workers.foundry.assembler import (
    assemble_workspace,
    make_gateway_repair_fn,
    run_bounded_repair_loop,
)
from workers.foundry.planner import build_composition_manifest
from workers.intelligence.model_gateway import ModelGateway

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_assemble_real_fastapi_app_and_run_harness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENVIOR_APPROVED_WORKSPACE_ROOTS", str(tmp_path))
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
        headers={"X-User-Role": "platform_admin"},
        json={"manifest": manifest, "output_root": str(tmp_path), "run_harness": False},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "sqlite-reporter" in body["copied_capabilities"]
    assert body["generated_adapters"] == ["adapters/db_adapter_sqlite_to_postgres.py"]
    assert (Path(body["workspace_path"]) / "app" / "main.py").is_file()
    assert (Path(body["workspace_path"]) / "Dockerfile").is_file()
    assert "integration" not in body


def test_bounded_repair_loop_recovers_broken_test(tmp_path: Path) -> None:
    manifest = build_composition_manifest(
        project_name="repair-demo",
        requirements="Build an inventory API",
        target_stack={"language": "python"},
        candidates=[],
    )
    out = assemble_workspace(manifest=manifest, output_root=tmp_path)
    ws = Path(out["workspace_path"])
    broken_test = ws / "tests" / "test_broken.py"
    broken_test.write_text("def test_fail(): assert 1 == 2\n", encoding="utf-8")

    def _repair(_attempt: int, _output: str) -> None:
        broken_test.write_text("def test_fail(): assert 2 == 2\n", encoding="utf-8")

    rep = run_bounded_repair_loop(ws, max_attempts=3, repair_fn=_repair)
    assert rep["passed"] is True
    assert rep["attempts"] == 2
    assert rep["history"][0]["tests_passed"] is False
    assert rep["history"][1]["tests_passed"] is True


def test_make_gateway_repair_fn_writes_diagnostic_log(tmp_path: Path) -> None:
    gw = ModelGateway(remote_provider=lambda _p: "Suggested fix: update assertion.")
    fn = make_gateway_repair_fn(tmp_path, gw)
    fn(1, "AssertionError: 1 == 2")
    log_file = tmp_path / "repair_attempt_1.md"
    assert log_file.is_file()
    assert "Suggested fix" in log_file.read_text(encoding="utf-8")
