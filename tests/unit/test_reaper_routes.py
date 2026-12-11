"""Unit tests for PR #1: /api/v1/builds/reap and /api/v1/builds/scale-idle."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

_CONTROL_PLANE_DIR = str(Path(__file__).resolve().parents[2] / "apps" / "control-plane")
if _CONTROL_PLANE_DIR not in sys.path:
    sys.path.insert(0, _CONTROL_PLANE_DIR)

from app.main import app  # noqa: E402

ADMIN_HEADERS = {"X-User-Role": "platform_admin"}


def test_reap_and_scale_idle_endpoints_dry_run() -> None:
    client = TestClient(app)
    r = client.post("/api/v1/builds/reap", headers=ADMIN_HEADERS)
    assert r.status_code == 200
    assert "reaped" in r.json()

    s = client.post(
        "/api/v1/builds/scale-idle",
        json={"services": ["envior-prod-dashboard"], "desired_count": 0},
        headers=ADMIN_HEADERS,
    )
    assert s.status_code == 200
    assert s.json()["desired_count"] == 0
    assert s.json()["dry_run"] is True
