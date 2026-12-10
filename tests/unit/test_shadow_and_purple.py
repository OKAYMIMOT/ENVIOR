"""Unit tests for Phase 5: Shadow Twin importer and Purple-Team replay."""

from __future__ import annotations

from workers.provisioning.shadow_twin import import_compose_to_manifest
from workers.simulation.purple_team import run_purple_team_replay


def test_import_compose_to_airgapped_manifest() -> None:
    compose = """
services:
  api:
    image: customer/api:1.2
    ports:
      - "8080:8080"
  redis:
    image: redis:7
"""
    manifest = import_compose_to_manifest("Acme Repro", compose)
    assert manifest["project"]["id"] == "acme-repro"
    assert manifest["network"]["outbound_policy"] == "deny"
    assert manifest["build"]["port"] == 8080
    assert [s["name"] for s in manifest["services"]] == ["api", "redis"]


def test_purple_team_replay_correlates_blocked_and_exposed() -> None:
    def fake_probe(method: str, url: str, payload: str) -> int:
        return 403 if "admin" in url or "169.254" in payload else 200

    report = run_purple_team_replay("http://preview.local", fake_probe)
    assert report["total_scenarios"] == 3
    assert report["blocked_count"] == 2
    assert report["all_blocked"] is False
