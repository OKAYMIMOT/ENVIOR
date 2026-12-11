"""Unit tests for PR #3: FDE Security Lab API routes."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

_CONTROL_PLANE_DIR = str(Path(__file__).resolve().parents[2] / "apps" / "control-plane")
if _CONTROL_PLANE_DIR not in sys.path:
    sys.path.insert(0, _CONTROL_PLANE_DIR)

from app.main import app  # noqa: E402

ADMIN_HEADERS = {"X-User-Role": "platform_admin"}


def test_fde_security_lab_routes(tmp_path: Path) -> None:
    client = TestClient(app)

    gate = client.post(
        "/api/v1/security/gate",
        json={"repo_path": str(tmp_path)},
        headers=ADMIN_HEADERS,
    )
    assert gate.status_code == 200
    assert gate.json()["passed"] is True

    bundle = client.post(
        "/api/v1/reports/bundle",
        json={"project_slug": "harborlight", "audit_events": [{"ok": True}]},
        headers=ADMIN_HEADERS,
    )
    assert bundle.status_code == 201
    assert len(bundle.json()["sha256"]) == 64

    twin = client.post(
        "/api/v1/shadow-twin/import",
        json={
            "project_name": "Customer App",
            "compose_yaml": "services:\n  api:\n    ports: ['9000:9000']",
        },
        headers=ADMIN_HEADERS,
    )
    assert twin.status_code == 201
    assert twin.json()["network"]["outbound_policy"] == "deny"
    assert twin.json()["build"]["port"] == 9000

    pt = client.post(
        "/api/v1/simulations/purple-team",
        json={"target_url": "http://preview.local", "dry_run": True},
        headers=ADMIN_HEADERS,
    )
    assert pt.status_code == 200
    assert pt.json()["all_blocked"] is True
