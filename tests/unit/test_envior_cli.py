"""Unit tests for the Envior CLI and API token authentication."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from packages.envior_cli import cli

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_cli_config_save_and_load(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg_file = tmp_path / "config.json"
    monkeypatch.delenv("ENVIOR_API_URL", raising=False)
    monkeypatch.delenv("ENVIOR_API_TOKEN", raising=False)
    monkeypatch.delenv("ENVIOR_USER_ROLE", raising=False)

    cli.save_config("https://enviorlab.app/", "tok-123", "platform_admin", config_path=cfg_file)
    loaded = cli.load_config(config_path=cfg_file)
    assert loaded == {
        "url": "https://enviorlab.app",
        "token": "tok-123",
        "role": "platform_admin",
    }

    monkeypatch.setenv("ENVIOR_API_TOKEN", "env-override")
    assert cli.load_config(config_path=cfg_file)["token"] == "env-override"


def test_cli_health_dispatch(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[tuple[str, str, Any]] = []

    def _fake_req(method: str, path: str, body: Any = None, config: Any = None) -> Any:
        calls.append((method, path, body))
        return {"status": "ok"}

    monkeypatch.setattr(cli, "api_request", _fake_req)
    assert cli.main(["health"]) == 0
    assert calls == [("GET", "/health", None)]
    assert json.loads(capsys.readouterr().out) == {"status": "ok"}


def test_api_token_auth_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIOR_AUTH_MODE", "token")
    monkeypatch.setenv("ENVIOR_API_TOKEN", "super-secret-cli-token")
    client = TestClient(app)

    # Missing token -> 401
    r1 = client.post(
        "/api/v1/projects",
        json={"slug": "tok-unauth", "name": "Unauth", "owner_team": "sec"},
    )
    assert r1.status_code == 401

    # Wrong token -> 401
    r2 = client.post(
        "/api/v1/projects",
        headers={"Authorization": "Bearer wrong-token"},
        json={"slug": "tok-wrong", "name": "Wrong", "owner_team": "sec"},
    )
    assert r2.status_code == 401

    # Valid token -> succeeds (or 409 if already exists)
    r3 = client.post(
        "/api/v1/projects",
        headers={
            "Authorization": "Bearer super-secret-cli-token",
            "X-User-Role": "platform_admin",
        },
        json={"slug": "tok-valid-cli", "name": "Valid CLI", "owner_team": "sec"},
    )
    assert r3.status_code in (201, 409)

    # Valid token without X-User-Role defaults to platform_admin -> succeeds
    r4 = client.post(
        "/api/v1/projects",
        headers={"Authorization": "Bearer super-secret-cli-token"},
        json={"slug": "tok-valid-default-role", "name": "Valid Default Role", "owner_team": "sec"},
    )
    assert r4.status_code in (201, 409)
