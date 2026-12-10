"""End-to-end integration test for Project -> Environment -> Workers -> AuditEvents."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from workers.reporting import ReportingRunner, ReportJobRequest
from workers.simulation import SimulationJobRequest, SimulationRunner
from workers.testing import TestingRunner, TestJobRequest

_CONTROL_PLANE_DIR = str(Path(__file__).resolve().parents[2] / "apps" / "control-plane")
if _CONTROL_PLANE_DIR not in sys.path:
    sys.path.insert(0, _CONTROL_PLANE_DIR)

from app.main import app  # noqa: E402

client = TestClient(app)
ADMIN_HEADERS = {"X-User-Role": "platform_admin"}


def test_full_poc_lifecycle_and_workers() -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"slug": "e2e-lab", "name": "E2E Lab", "owner_team": "platform"},
        headers=ADMIN_HEADERS,
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    env = client.post(
        "/api/v1/environments",
        json={"project_id": project_id, "name": "e2e-sandbox"},
        headers=ADMIN_HEADERS,
    )
    assert env.status_code == 201
    env_id = env.json()["id"]

    for next_state in [
        "VALIDATING",
        "QUEUED",
        "PROVISIONING",
        "CONFIGURING",
        "DEPLOYING",
        "HEALTH_CHECK",
        "READY",
    ]:
        res = client.patch(
            f"/api/v1/environments/{env_id}/state",
            json={"state": next_state},
            headers=ADMIN_HEADERS,
        )
        assert res.status_code == 200
        assert res.json()["state"] == next_state

    assert TestingRunner().run(TestJobRequest(environment_id=env_id)).passed is True
    assert SimulationRunner().run(SimulationJobRequest(environment_id=env_id)).succeeded is True
    report = ReportingRunner().run(ReportJobRequest(environment_id=env_id))
    assert "Status: READY" in report.content

    events = client.get("/api/v1/audit-events")
    assert events.status_code == 200
    actions = {e["action"] for e in events.json() if e["resource_id"] == env_id}
    assert "environment.requested" in actions
    assert "environment.state.ready" in actions

    # 5. Dispatch testing, simulation, and reporting worker jobs
    for job_type in ("testing", "simulation", "reporting"):
        job_resp = client.post(
            f"/api/v1/environments/{env_id}/jobs",
            headers={"X-User-Role": "platform_admin"},
            json={"job_type": job_type, "target": "default"},
        )
        assert job_resp.status_code == 202
        assert job_resp.json()["status"] == "QUEUED"
        assert job_resp.json()["job_type"] == job_type

    bad_job = client.post(
        f"/api/v1/environments/{env_id}/jobs",
        headers={"X-User-Role": "platform_admin"},
        json={"job_type": "invalid_type", "target": "default"},
    )
    assert bad_job.status_code == 400

    # 6. Register and list project templates
    tpl_resp = client.post(
        "/api/v1/templates",
        headers=ADMIN_HEADERS,
        json={"slug": "web-application", "name": "Web Application", "version": "1.0.0"},
    )
    assert tpl_resp.status_code == 201
    tpl_list = client.get("/api/v1/templates")
    assert tpl_list.status_code == 200
    assert any(t["slug"] == "web-application" for t in tpl_list.json())
