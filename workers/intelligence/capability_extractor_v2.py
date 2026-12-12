"""Phase 2 PR L: Evidence-backed extraction of actual reusable capabilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from workers.intelligence.runtime_intelligence import detect_runtime_and_tests
from workers.intelligence.snapshot import create_repository_snapshot
from workers.intelligence.structural_dna import build_structural_dna
from workers.intelligence.workflow_permission import analyze_workflows_and_permissions

GENERIC_FOLDER_NAMES: frozenset[str] = frozenset(
    {
        "utils",
        "helpers",
        "common",
        "misc",
        "shared",
        "src",
        "lib",
        "tmp",
        "temp",
        "scripts",
        "tests",
        "test",
        "docs",
    }
)


def extract_reusable_capabilities(
    repo_path: Path,
    *,
    repo_url: str = "",
    commit_sha: str | None = None,
) -> list[dict[str, Any]]:
    """Extract components, subsystems, and blueprints with strict functional-boundary evidence."""
    snapshot = create_repository_snapshot(repo_path, repo_url=repo_url, commit_sha=commit_sha)
    dna = build_structural_dna(repo_path, repo_url=repo_url, commit_sha=snapshot.commit_sha)
    wf = analyze_workflows_and_permissions(repo_path, commit_sha=snapshot.commit_sha)
    runtime = detect_runtime_and_tests(repo_path)

    primary_license = snapshot.licenses[0].spdx_id if snapshot.licenses else "unknown"

    # Group modules by top-level functional folder (excluding generic folder names)
    groups: dict[str, list[dict[str, Any]]] = {}
    for mod in dna["modules"]:
        parts = Path(mod["path"]).parts
        if len(parts) < 2:
            continue
        folder = parts[0]
        if folder.lower() in GENERIC_FOLDER_NAMES:
            continue
        groups.setdefault(folder, []).append(mod)

    extracted: list[dict[str, Any]] = []
    for folder, mods in sorted(groups.items()):
        source_paths = sorted(m["path"] for m in mods)
        prefix = f"{folder}/"
        routes = [r for r in dna["routes"] if str(r.get("evidence", "")).startswith(prefix)]
        models = [m for m in dna["models"] if str(m.get("evidence", "")).startswith(prefix)]
        configs = [
            c["name"]
            for c in dna["config_requirements"]
            if str(c.get("evidence", "")).startswith(prefix)
        ]
        deps = sorted({imp for m in mods for imp in m.get("imports", [])})
        symbols = [s["name"] for m in mods for s in m.get("symbols", [])]
        perms = [
            b["enforcement"]
            for b in wf["auth_boundaries"]
            if str(b.get("evidence", "")).startswith(prefix)
        ]
        matching_tests = [
            t for t in runtime["discovered_test_files"] if folder.lower() in t.lower()
        ]

        # Must have real functional boundary evidence (routes, models, or >=2 symbols)
        if not routes and not models and len(symbols) < 2:
            continue

        if routes and models:
            level = "subsystem"
        elif routes or models or len(symbols) >= 2:
            level = "component"
        else:
            continue

        extracted.append(
            {
                "name": folder,
                "level": level,
                "source_paths": source_paths,
                "dependency_closure": deps,
                "interfaces": routes or [{"symbol": s} for s in symbols[:10]],
                "required_config": sorted(set(configs)),
                "data_models": [m["name"] for m in models],
                "permissions": sorted(set(perms)),
                "test_evidence": matching_tests,
                "license": primary_license,
                "provenance": {
                    "repository": repo_url,
                    "snapshot_id": snapshot.snapshot_id,
                    "commit_sha": snapshot.commit_sha,
                },
            }
        )

    # Identify application blueprint if entrypoints + deployment structure exist
    if dna["entrypoints"] and dna["build_deployment"]:
        extracted.append(
            {
                "name": f"{repo_path.name}-blueprint",
                "level": "blueprint",
                "source_paths": sorted(
                    {ep["path"] for ep in dna["entrypoints"]} | set(dna["build_deployment"])
                ),
                "dependency_closure": sorted({e["target"] for e in dna["dependency_edges"]}),
                "interfaces": dna["routes"],
                "required_config": sorted({c["name"] for c in dna["config_requirements"]}),
                "data_models": [m["name"] for m in dna["models"]],
                "permissions": wf["roles_and_permissions"],
                "test_evidence": runtime["discovered_test_files"],
                "license": primary_license,
                "provenance": {
                    "repository": repo_url,
                    "snapshot_id": snapshot.snapshot_id,
                    "commit_sha": snapshot.commit_sha,
                },
            }
        )

    return extracted
