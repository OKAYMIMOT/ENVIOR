"""Tests for Project Evolution Engine and ModelGateway local/remote routing benchmark."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from workers.intelligence.model_gateway import ModelGateway

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_evolution_plan_api_and_model_gateway_benchmark(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENVIOR_APPROVED_WORKSPACE_ROOTS", str(tmp_path))
    (tmp_path / "main.py").write_text("print('app')\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text("def test_ok(): assert True\n")

    client = TestClient(app)
    resp = client.post(
        "/api/v1/compositions/evolution/plan",
        headers={"X-User-Role": "platform_admin"},
        json={"repo_path": str(tmp_path), "project_name": "legacy-app"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["safe_to_refactor"] is True
    assert body["security_passed"] is True

    gw = ModelGateway(
        local_provider=lambda p: f"local:{len(p)}", remote_provider=lambda p: "remote"
    )
    r1 = gw.invoke(task_type="evolution", prompt="audit legacy-app", prefer_local=True)
    assert r1["provider"] == "local"
