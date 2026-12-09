"""Unit tests for Control Plane RBAC dependency and TestingRunner."""

import base64
import hashlib
import hmac
import json
from typing import Annotated

import pytest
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
    assert client.get("/admin-only", headers={"X-User-Role": "read_only_viewer"}).status_code == 403
    assert client.get("/admin-only", headers={"X-User-Role": "platform_admin"}).status_code == 200


def test_testing_runner_smoke() -> None:
    result = TestingRunner().run(TestJobRequest(environment_id="env-123", suite="smoke"))
    assert result.passed is True
    assert "env-123" in result.summary


def test_jwt_auth_allows_valid_token_and_rejects_invalid(monkeypatch) -> None:
    import base64
    import hashlib
    import hmac
    import json

    secret = "test-secret"
    monkeypatch.setenv("ENVIOR_AUTH_MODE", "jwt")
    monkeypatch.setenv("ENVIOR_JWT_SECRET", secret)

    def make_jwt(role: str) -> str:
        def b64(obj: dict[str, object]) -> str:
            raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

        h = b64({"alg": "HS256", "typ": "JWT"})
        p = b64({"sub": "user-1", "role": role})
        sig = hmac.new(secret.encode("utf-8"), f"{h}.{p}".encode(), hashlib.sha256).digest()
        s = base64.urlsafe_b64encode(sig).rstrip(b"=").decode("ascii")
        return f"{h}.{p}.{s}"

    mini_app = FastAPI()

    @mini_app.get("/admin-only")
    def admin_only(_role: AdminRole) -> dict[str, str]:
        return {"ok": "yes"}

    client = TestClient(mini_app)
    assert client.get("/admin-only").status_code == 401
    assert (
        client.get(
            "/admin-only", headers={"Authorization": f"Bearer {make_jwt('platform_admin')}"}
        ).status_code
        == 200
    )


def test_oidc_bearer_verification(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "test-oidc-secret"
    monkeypatch.setenv("ENVIOR_AUTH_MODE", "oidc")
    monkeypatch.setenv("ENVIOR_JWT_SECRET", secret)
    monkeypatch.setenv("ENVIOR_OIDC_ISSUER", "https://auth.envior.local")
    monkeypatch.setenv("ENVIOR_OIDC_AUDIENCE", "envior-api")

    def make_oidc_jwt(iss: str, aud: str) -> str:
        def b64(obj: dict[str, object]) -> str:
            raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

        h = b64({"alg": "HS256", "typ": "JWT"})
        p = b64({"sub": "user-1", "role": "platform_admin", "iss": iss, "aud": aud})
        sig = hmac.new(secret.encode("utf-8"), f"{h}.{p}".encode(), hashlib.sha256).digest()
        s = base64.urlsafe_b64encode(sig).rstrip(b"=").decode("ascii")
        return f"{h}.{p}.{s}"

    mini_app = FastAPI()

    @mini_app.get("/admin-only")
    def admin_only(_role: AdminRole) -> dict[str, str]:
        return {"ok": "yes"}

    client = TestClient(mini_app)
    valid_token = make_oidc_jwt("https://auth.envior.local", "envior-api")
    assert (
        client.get(
            "/admin-only",
            headers={"Authorization": f"Bearer {valid_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/admin-only",
            headers={
                "Authorization": f"Bearer {make_oidc_jwt('https://evil.local', 'envior-api')}"
            },
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/admin-only",
            headers={
                "Authorization": f"Bearer {make_oidc_jwt('https://auth.envior.local', 'other-aud')}"
            },
        ).status_code
        == 401
    )
