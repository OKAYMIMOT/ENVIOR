"""End-to-end Seed Corpus Proof & Baseline Benchmark runner (Handoff §14)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from workers.foundry.assembler import assemble_workspace
from workers.foundry.planner import build_composition_manifest
from workers.intelligence.dna_analyzer import analyze_repository
from workers.testing.integration_harness import run_integration_harness


def run_seed_proof(
    *,
    seed_repos: dict[str, Path],
    output_root: Path,
    first_party_repos: set[str] | None = None,
) -> dict[str, Any]:
    """Analyze seed repos, plan & assemble an inventory-ops proof app, and benchmark."""
    t0 = time.perf_counter()
    dna_reports: dict[str, dict[str, Any]] = {}
    candidates: list[dict[str, Any]] = []
    first_party = first_party_repos or set()

    for name, path in seed_repos.items():
        if not path.is_dir():
            continue
        dna = analyze_repository(path, name=name, commit_sha="pinned-local")
        dna_reports[name] = dna
        detected_lic = dna["identity"]["license"]
        effective_lic = (
            "first-party" if detected_lic == "unknown" and name in first_party else detected_lic
        )
        candidates.append(
            {
                "name": f"{name}-core",
                "languages": [lang.lower() for lang in dna["technology"]["languages"]]
                or ["python"],
                "license": effective_lic,
                "maturity": "L3" if dna["quality"]["test_file_count"] > 0 else "L1",
                "source_commit": "pinned-local",
            }
        )

    manifest = build_composition_manifest(
        project_name="inventory-ops-proof",
        requirements="Distribution & inventory operations app with RBAC, API, and tests",
        target_stack={"language": "python"},
        candidates=candidates,
    )
    assembled = assemble_workspace(manifest=manifest, output_root=output_root)
    harness = run_integration_harness(Path(assembled["workspace_path"]))
    elapsed = round(time.perf_counter() - t0, 3)

    return {
        "repos_analyzed": sorted(dna_reports.keys()),
        "manifest": manifest,
        "assembled": assembled,
        "integration": harness,
        "benchmark": {
            "elapsed_seconds": elapsed,
            "reused_capabilities": len(manifest["selected_capabilities"]),
            "ready_for_promotion": harness["ready_for_promotion"],
        },
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    res = run_seed_proof(seed_repos={"envior": root}, output_root=root / ".tmp_proof")
    print(json.dumps(res["benchmark"], indent=2))
