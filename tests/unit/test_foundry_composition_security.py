"""Phase 0 PR A regression tests: Foundry composition security & authorization."""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from workers.foundry.assembler import (
    apply_fenced_file_patches,
    assemble_workspace,
    resolve_approved_path,
    validate_identifier,
    validate_project_name,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402

client = TestClient(app)
AUTH_HEADERS = {"X-User-Role": "platform_admin"}


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        (
            "/api/v1/compositions/plan",
            {
                "project_name": "demo-app",
                "requirements": "Build an API",
                "target_stack": {"language": "python"},
            },
        ),
        (
            "/api/v1/compositions/assemble",
            {"manifest": {"project_name": "demo-app"}, "output_root": "/tmp/ws"},
        ),
        (
            "/api/v1/compositions/evolution/plan",
            {"repo_path": "/tmp/ws", "project_name": "demo-app"},
        ),
        (
            "/api/v1/compositions/intake",
            {"project_name": "demo-app", "prompt": "Build an inventory API"},
        ),
    ],
)
def test_unauthenticated_requests_rejected(path: str, payload: dict[str, object]) -> None:
    resp = client.post(path, json=payload)
    assert resp.status_code == 401


def test_read_only_role_cannot_invoke_foundry_endpoints() -> None:
    resp = client.post(
        "/api/v1/compositions/plan",
        headers={"X-User-Role": "read_only_viewer"},
        json={
            "project_name": "demo-app",
            "requirements": "Build an API",
            "target_stack": {"language": "python"},
        },
    )
    assert resp.status_code == 403


def test_token_auth_mode_rejects_missing_or_bad_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIOR_AUTH_MODE", "token")
    monkeypatch.setenv("ENVIOR_API_TOKEN", "super-secret-token")

    resp_no_auth = client.post(
        "/api/v1/compositions/intake",
        json={"project_name": "demo-app", "prompt": "Build an inventory API"},
    )
    assert resp_no_auth.status_code == 401

    resp_ok = client.post(
        "/api/v1/compositions/intake",
        headers={"Authorization": "Bearer super-secret-token"},
        json={"project_name": "demo-app", "prompt": "Build an inventory API"},
    )
    assert resp_ok.status_code == 200


@pytest.mark.parametrize(
    "bad_name",
    [
        'demo", version="1"); __import__("os").system("echo pwn") #',
        'demo\nimport os\nos.system("id")',
        "../escape-app",
        "bad/slash",
        "bad\\backslash",
        "a",
    ],
)
def test_malicious_project_names_rejected(bad_name: str, tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        validate_project_name(bad_name)

    with pytest.raises(ValueError):
        assemble_workspace(manifest={"project_name": bad_name}, output_root=tmp_path)


def test_malicious_capability_and_adapter_names_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        validate_identifier('cap"""; import os; os.system("id") #"""', field="capability_name")

    with pytest.raises(ValueError):
        assemble_workspace(
            manifest={
                "project_name": "safe-app",
                "selected_capabilities": [
                    {"capability_name": 'evil"""; import os #"""'}
                ],
            },
            output_root=tmp_path,
        )

    with pytest.raises(ValueError):
        assemble_workspace(
            manifest={
                "project_name": "safe-app",
                "required_adapters": ['evil"""; import os #"""'],
            },
            output_root=tmp_path,
        )


def test_generated_code_uses_safe_serialization_and_parses(tmp_path: Path) -> None:
    out = assemble_workspace(
        manifest={
            "project_name": "safe-demo_v1.0",
            "requirements": "Build an inventory API",
            "selected_capabilities": [{"capability_name": "jwt-auth"}],
            "required_adapters": ["db-adapter:sqlite-to-postgres"],
        },
        output_root=tmp_path,
    )
    ws = Path(out["workspace_path"])
    for py_file in [
        ws / "app" / "main.py",
        ws / "tests" / "test_api.py",
        ws / "capabilities" / "jwt-auth" / "__init__.py",
        ws / "adapters" / "db_adapter_sqlite_to_postgres.py",
    ]:
        source = py_file.read_text(encoding="utf-8")
        ast.parse(source)


def test_unapproved_output_root_and_path_traversal_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    approved = tmp_path / "approved"
    approved.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("ENVIOR_APPROVED_WORKSPACE_ROOTS", str(approved))

    # Outside approved root rejected via API
    resp = client.post(
        "/api/v1/compositions/assemble",
        headers=AUTH_HEADERS,
        json={
            "manifest": {"project_name": "demo-app"},
            "output_root": str(outside),
            "run_harness": False,
        },
    )
    assert resp.status_code == 422

    # Path traversal rejected
    traversal = approved / ".." / "outside"
    with pytest.raises(ValueError, match="traversal"):
        resolve_approved_path(traversal, approved_roots=[approved])


def test_symlink_escape_rejected(tmp_path: Path) -> None:
    approved = tmp_path / "approved"
    approved.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = approved / "escape-link"
    try:
        os.symlink(outside, link, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this Windows host")

    with pytest.raises(ValueError, match="symlink"):
        resolve_approved_path(link, approved_roots=[approved])

    # Also verify fenced file patches reject symlinks
    ws = tmp_path / "ws"
    ws.mkdir()
    ws_link = ws / "linked"
    os.symlink(outside, ws_link, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        apply_fenced_file_patches(ws, "FILE: linked/pwn.py\n```python\nprint(1)\n```")


def test_generated_code_cannot_execute_inside_control_plane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENVIOR_APPROVED_WORKSPACE_ROOTS", str(tmp_path))
    resp = client.post(
        "/api/v1/compositions/assemble",
        headers=AUTH_HEADERS,
        json={
            "manifest": {"project_name": "demo-app"},
            "output_root": str(tmp_path),
            "run_harness": True,
        },
    )
    assert resp.status_code == 403
    assert "control plane" in resp.json()["detail"].lower()
