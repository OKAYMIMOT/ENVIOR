"""Unit tests for Control Plane RBAC dependency and TestingRunner."""

from typing import Annotated

from app.auth import require_permission
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from packages.common_models.rbac import Permission, Role
from workers.testing import TestingRunner, TestJobRequest

AdminRole = Annotated[Role, Depends(require_permission(Permission.PLATFORM_ADMINISTER))]


def test_require_permission_allows_and_denies() -> None:
    mini_app = FastAPI()

    @mini_app.get("/admin-only")
    def admin_only(_role: AdminRole) -> dict[str, str]:
        return {"ok": "yes"}

    client = TestClient(mini_app)
    assert (
        client.get("/admin-only", headers={"X-User-Role": "read_only_viewer"}).status_code == 403
    )
    assert client.get("/admin-only", headers={"X-User-Role": "platform_admin"}).status_code == 200


def test_testing_runner_smoke() -> None:
    result = TestingRunner().run(TestJobRequest(environment_id="env-123", suite="smoke"))
    assert result.passed is True
    assert "env-123" in result.summary
