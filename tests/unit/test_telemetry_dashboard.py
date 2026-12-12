"""Phase 5 PR Y tests: truthful 10-section developer dashboard telemetry."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from workers.reporting.telemetry_dashboard import DASHBOARD_SECTIONS, build_dashboard_telemetry

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_dashboard_telemetry_api_endpoint() -> None:
    resp = TestClient(app).get("/api/v1/telemetry/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["fabricated_data"] is False
    assert set(body["sections"].keys()) == set(DASHBOARD_SECTIONS)


def test_dashboard_telemetry_has_all_10_sections_and_never_fabricates() -> None:
    empty = build_dashboard_telemetry()
    assert empty["fabricated_data"] is False
    assert set(empty["sections"].keys()) == set(DASHBOARD_SECTIONS)
    assert empty["sections"]["overview"]["status"] == "idle"
    assert empty["sections"]["overview"]["active_agent_runs"] == 0
    assert empty["sections"]["models"]["calls_recorded"] == 0

    populated = build_dashboard_telemetry(
        repositories=[{"name": "envior", "commit_sha": "a" * 40}],
        capabilities=[{"name": "billing", "maturity": "L4"}],
        agent_runs=[{"id": "run-1", "status": "running"}],
        model_history=[{"tier": "local_intelligence", "cost_usd": 0.0}],
    )
    assert populated["sections"]["overview"]["status"] == "active"
    assert populated["sections"]["capability_library"]["verified_count"] == 1
    assert populated["sections"]["repositories"]["revisions"][0]["commit_sha"] == "a" * 40
