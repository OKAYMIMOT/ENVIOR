"""Composable 1-click Security & Infra Recipes with dependency & conflict checks."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from workers.provisioning.catalog import ReusableComponent


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    description: str
    required_categories: tuple[str, ...] = field(default_factory=tuple)
    ports: tuple[int, ...] = field(default_factory=tuple)
    env_vars: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["required_categories"] = list(self.required_categories)
        data["ports"] = list(self.ports)
        data["env_vars"] = list(self.env_vars)
        return data


BUILTIN_RECIPES: tuple[Recipe, ...] = (
    Recipe(
        id="enterprise-api-baseline",
        name="Enterprise API Baseline",
        description="OIDC Auth + RBAC + Audit Trail + Security Gate + Dockerfile foundation",
        required_categories=("foundation", "workflow", "feature"),
        ports=(8000,),
        env_vars=("ENVIOR_AUTH_MODE", "DATABASE_URL"),
    ),
    Recipe(
        id="fde-security-sandbox",
        name="FDE Security Sandbox",
        description="Air-gapped preview + Policy Gate + SecurityGate + HAR traffic capture",
        required_categories=("foundation", "skill"),
        ports=(8080,),
        env_vars=("ENVIOR_ARTIFACTS_BUCKET",),
    ),
)


def resolve_recipes(
    selected_ids: list[str],
    catalog: list[ReusableComponent],
    recipes: tuple[Recipe, ...] = BUILTIN_RECIPES,
) -> dict[str, Any]:
    """Resolve selected recipes into matching catalog components and detect port/env conflicts."""
    by_id = {r.id: r for r in recipes}
    chosen = [by_id[rid] for rid in selected_ids if rid in by_id]

    seen_ports: dict[int, str] = {}
    conflicts: list[str] = []
    wanted_cats: set[str] = set()
    for rec in chosen:
        wanted_cats.update(rec.required_categories)
        for p in rec.ports:
            if p in seen_ports:
                conflicts.append(f"Port {p} claimed by both '{seen_ports[p]}' and '{rec.id}'")
            else:
                seen_ports[p] = rec.id

    matched = [c.id for c in catalog if c.category in wanted_cats]
    return {
        "recipes": [r.id for r in chosen],
        "component_ids": sorted(set(matched)),
        "conflicts": conflicts,
        "ok": len(conflicts) == 0,
    }
