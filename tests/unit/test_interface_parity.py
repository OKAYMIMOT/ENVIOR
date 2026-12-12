"""Phase 5 PR X tests: API, CLI, and MCP parity + OpenAPI contract verification."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from packages.common_models.rbac import Role
from packages.envior_mcp.adapter import EnviorMcpAdapter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402

client = TestClient(app)


def test_mcp_job_parity_and_rbac_enforcement() -> None:
    calls: list[tuple[str, str]] = []
    admin_mcp = EnviorMcpAdapter(
        requester=lambda m, p, _b=None: calls.append((m, p)) or {"method": m, "path": p},
        caller_role=Role.PLATFORM_ADMIN,
    )
    assert admin_mcp.call_tool("jobs.create", {"job_type": "analyze"})["path"] == "/api/v1/jobs"
    assert admin_mcp.call_tool("jobs.status", {"job_id": "job-1"})["path"] == "/api/v1/jobs/job-1"
    assert (
        admin_mcp.call_tool("jobs.cancel", {"job_id": "job-1"})["path"]
        == "/api/v1/jobs/job-1/cancel"
    )

    ro_mcp = EnviorMcpAdapter(
        requester=lambda m, p, _b=None: {"method": m, "path": p},
        caller_role=Role.READ_ONLY_VIEWER,
        is_project_member=True,
    )
    assert ro_mcp.call_tool("jobs.list")["path"] == "/api/v1/jobs"
    with pytest.raises(PermissionError, match="lacks permission"):
        ro_mcp.call_tool("jobs.create", {"job_type": "analyze"})
    with pytest.raises(PermissionError, match="lacks permission"):
        ro_mcp.call_tool("jobs.cancel", {"job_id": "job-1"})


def test_openapi_contract_exposes_canonical_endpoints() -> None:
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    assert "/api/v1/jobs" in paths
    assert "/api/v1/jobs/{job_id}/cancel" in paths
    assert "/api/v1/capabilities/indexes" in paths
    assert "/api/v1/compositions/plan" in paths
    assert "/api/v1/compositions/assemble" in paths
