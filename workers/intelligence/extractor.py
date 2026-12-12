"""Automated Capability Extraction from Software DNA v2 (with provenance & evidence)."""

from __future__ import annotations

from typing import Any


def extract_capabilities_from_dna(dna: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministically extract component, subsystem, and blueprint candidates from DNA."""
    identity = dna.get("identity", {})
    repo_name = str(identity.get("name", "unknown"))
    source_url = str(identity.get("source_url", ""))
    commit_sha = str(identity.get("commit_sha", "HEAD"))
    license_name = str(identity.get("license", "unknown"))
    languages = [str(x).lower() for x in dna.get("technology", {}).get("languages", [])]

    extracted: list[dict[str, Any]] = []

    routes = dna.get("interfaces", {}).get("routes", [])
    if routes:
        extracted.append(
            {
                "name": f"{repo_name}-api-subsystem",
                "level": "subsystem",
                "summary": f"HTTP API subsystem with {len(routes)} extracted route(s).",
                "source_repo": source_url,
                "source_commit": commit_sha,
                "license": license_name,
                "maturity": "L2",
                "evidence_refs": [str(r.get("evidence", "")) for r in routes[:10]],
                "supported_stacks": languages,
            }
        )

    models = dna.get("data", {}).get("models", [])
    if models:
        extracted.append(
            {
                "name": f"{repo_name}-data-models",
                "level": "component",
                "summary": f"Data model layer with {len(models)} schema/ORM class(es).",
                "source_repo": source_url,
                "source_commit": commit_sha,
                "license": license_name,
                "maturity": "L2",
                "evidence_refs": [str(m.get("evidence", "")) for m in models[:10]],
                "supported_stacks": languages,
            }
        )

    containers = dna.get("deployment", {}).get("container_files", [])
    if containers:
        extracted.append(
            {
                "name": f"{repo_name}-container-blueprint",
                "level": "blueprint",
                "summary": f"Containerized deployment blueprint ({len(containers)} file(s)).",
                "source_repo": source_url,
                "source_commit": commit_sha,
                "license": license_name,
                "maturity": "L1",
                "evidence_refs": [str(c) for c in containers[:10]],
                "supported_stacks": languages,
            }
        )

    return extracted
