"""Phase 5 tests: Compatibility Engine outcomes and API route."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

from workers.intelligence.compatibility import evaluate_compatibility

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.main import app  # noqa: E402


def test_compatibility_outcomes() -> None:
    target = {"language": "python", "database": "postgres", "auth": "oidc"}

    # Verified
    r1 = evaluate_compatibility(
        target_stack=target,
        capability={
            "languages": ["python"],
            "database": "postgres",
            "auth": "oidc",
            "license": "MIT",
            "maturity": "L3",
        },
    )
    assert r1["outcome"] == "verified"

    # Adapter required (DB mismatch)
    r2 = evaluate_compatibility(
        target_stack=target,
        capability={
            "languages": ["python"],
            "database": "sqlite",
            "auth": "oidc",
            "license": "MIT",
            "maturity": "L3",
        },
    )
    assert r2["outcome"] == "adapter_required"
    assert "db-adapter:sqlite-to-postgres" in r2["adapters_required"]

    # Incompatible language
    r3 = evaluate_compatibility(
        target_stack=target,
        capability={"languages": ["go"], "license": "MIT", "maturity": "L4"},
    )
    assert r3["outcome"] == "incompatible"

    # Blocked by license
    r4 = evaluate_compatibility(
        target_stack=target,
        capability={"languages": ["python"], "license": "AGPL-3.0", "maturity": "L5"},
    )
    assert r4["outcome"] == "blocked"

    # Unverified maturity
    r5 = evaluate_compatibility(
        target_stack=target,
        capability={"languages": ["python"], "license": "MIT", "maturity": "L1"},
    )
    assert r5["outcome"] == "unverified"


def test_compatibility_api_endpoint() -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/v1/capabilities/compatibility/evaluate",
        json={
            "target_stack": {"language": "python"},
            "capability": {"languages": ["python"], "license": "MIT", "maturity": "L3"},
        },
    )
    assert resp.status_code == 200
    assert resp.json()["outcome"] == "verified"
