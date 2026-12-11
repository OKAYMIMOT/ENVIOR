"""Phase 9 tests: Provider-neutral ModelGateway and allowlisted EnviorMcpAdapter."""

from __future__ import annotations

from typing import Any

import pytest

from packages.envior_mcp.adapter import EnviorMcpAdapter
from workers.intelligence.model_gateway import ModelGateway, redact_secrets


def test_secret_redaction_and_gateway_caching() -> None:
    raw = "key=AKIAIOSFODNN7EXAMPLE token=ghp_123456789012345678901234"
    redacted = redact_secrets(raw)
    assert "AKIAIOSFODNN7EXAMPLE" not in redacted
    assert "ghp_" not in redacted
    assert "[REDACTED]" in redacted

    calls: list[str] = []
    gw = ModelGateway(
        local_provider=lambda p: (calls.append(p) or f"local:{p}"),
        remote_provider=lambda p: f"remote:{p}",
        max_prompt_chars=500,
    )

    r1 = gw.invoke(task_type="summarize", prompt="analyze envior")
    assert r1["provider"] == "local"
    assert r1["cached"] is False

    # Identical prompt hits cache
    r2 = gw.invoke(task_type="summarize", prompt="analyze envior")
    assert r2["provider"] == "cache"
    assert r2["cached"] is True
    assert len(calls) == 1

    # Exceeding budget raises ValueError
    with pytest.raises(ValueError):
        gw.invoke(task_type="summarize", prompt="x" * 501)


def test_mcp_adapter_allowlist_and_delegation() -> None:
    recorded: list[tuple[str, str, Any]] = []
    adapter = EnviorMcpAdapter(
        requester=lambda m, p, b=None: (recorded.append((m, p, b)) or {"ok": True})
    )

    assert adapter.call_tool("health") == {"ok": True}
    assert recorded[-1] == ("GET", "/health", None)

    assert adapter.call_tool("software_dna.get", {"repo_id": "r-1"}) == {"ok": True}
    assert recorded[-1] == ("GET", "/api/v1/software-dna/r-1", None)

    with pytest.raises(PermissionError):
        adapter.call_tool("shell.exec", {"cmd": "rm -rf /"})
