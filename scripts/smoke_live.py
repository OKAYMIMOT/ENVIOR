"""Live end-to-end smoke verification suite against https://enviorlab.app."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from typing import Any

from packages.envior_cli.cli import api_request, load_config


def run_live_smoke() -> dict[str, Any]:
    cfg = load_config()
    base = cfg["url"]

    # 1. Public health check
    health = api_request("GET", "/health", config=cfg)
    assert health == {"status": "ok"}, f"Unexpected health: {health}"

    # 2. Unauthenticated write must be rejected (401)
    unauth_req = urllib.request.Request(
        f"{base}/api/v1/projects",
        data=json.dumps({"slug": "smoke-unauth", "name": "Unauth", "owner_team": "sec"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    unauth_status = 0
    try:
        urllib.request.urlopen(unauth_req, timeout=15)
    except urllib.error.HTTPError as exc:
        unauth_status = exc.code
    assert unauth_status == 401, f"Expected 401 for unauth write, got {unauth_status}"

    # 3. Authenticated Foundry intake & plan
    intake = api_request(
        "POST",
        "/api/v1/compositions/intake",
        {"project_name": "smoke-ops", "prompt": "Build an inventory platform with RBAC"},
        config=cfg,
    )
    assert "Item" in intake["entities"]

    plan = api_request(
        "POST",
        "/api/v1/compositions/plan",
        {
            "project_name": "smoke-ops",
            "requirements": "Inventory platform",
            "target_stack": {"language": "python"},
            "candidates": [
                {
                    "name": "envior-core",
                    "languages": ["python"],
                    "license": "MIT",
                    "maturity": "L3",
                    "source_commit": "main",
                }
            ],
        },
        config=cfg,
    )
    assert plan["reuse_decisions"][0]["reuse_mode"] == "reuse_unchanged"

    # 4. Authenticated catalog & repository reads
    repos = api_request("GET", "/api/v1/repositories", config=cfg)
    caps = api_request("GET", "/api/v1/capabilities", config=cfg)

    return {
        "url": base,
        "health": health["status"],
        "unauth_write_status": unauth_status,
        "intake_entities": intake["entities"],
        "plan_reuse_mode": plan["reuse_decisions"][0]["reuse_mode"],
        "persisted_repos": len(repos),
        "persisted_capabilities": len(caps),
        "smoke_passed": True,
    }


if __name__ == "__main__":
    print(json.dumps(run_live_smoke(), indent=2))
    sys.exit(0)
