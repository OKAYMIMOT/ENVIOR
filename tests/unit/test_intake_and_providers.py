"""Tests for Ollama/Gemini ModelGateway fallback and Requirements Intake API."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from workers.intelligence.model_gateway import ModelGateway

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_gateway_falls_back_from_local_to_remote() -> None:
    def _broken_local(_p: str) -> str:
        raise ConnectionRefusedError("Ollama not running")

    gw = ModelGateway(local_provider=_broken_local, remote_provider=lambda p: f"gemini:{p}")
    res = gw.invoke(task_type="plan", prompt="build inventory app", prefer_local=True)
    assert res["provider"] == "remote"
    assert res["output"] == "gemini:build inventory app"
    assert res["latency_ms"] >= 0.0


def test_requirements_intake_endpoint() -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/v1/compositions/intake",
        headers={"X-User-Role": "platform_admin"},
        json={
            "project_name": "inventory-ops",
            "prompt": "Build a multi-tenant inventory platform with permissions and reporting",
        },
    )
    assert resp.status_code == 200
    spec = resp.json()
    assert "Item" in spec["entities"]
    assert "Report" in spec["entities"]
    assert "rbac_enforced" in spec["constraints"]
    assert any(ep["path"] == "/api/v1/items" for ep in spec["endpoints"])
