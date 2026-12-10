"""Unit tests for Phase 6: Composable Security & Infra Recipes."""

from __future__ import annotations

from workers.provisioning.catalog import ReusableComponent
from workers.provisioning.recipes import Recipe, resolve_recipes


def test_resolve_recipes_matches_components_and_detects_port_conflicts() -> None:
    catalog = [
        ReusableComponent(
            id="envior:foundation:docker",
            source_project="envior",
            source_type="local_repo",
            source_ref="/tmp",
            category="foundation",
            name="docker",
            summary="Docker foundation",
        )
    ]
    ok = resolve_recipes(["enterprise-api-baseline"], catalog)
    assert ok["ok"] is True
    assert ok["component_ids"] == ["envior:foundation:docker"]

    r1 = Recipe("r1", "R1", "d1", ("foundation",), ports=(8000,))
    r2 = Recipe("r2", "R2", "d2", ("skill",), ports=(8000,))
    bad = resolve_recipes(["r1", "r2"], catalog, recipes=(r1, r2))
    assert bad["ok"] is False
    assert "Port 8000" in bad["conflicts"][0]
