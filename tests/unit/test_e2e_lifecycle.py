"""End-to-end integration test for Project -> Environment -> Workers -> AuditEvents."""

from app.main import app
from fastapi.testclient import TestClient

from workers.reporting import ReportingRunner, ReportJobRequest
from workers.simulation import SimulationJobRequest, SimulationRunner
from workers.testing import TestingRunner, TestJobRequest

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
