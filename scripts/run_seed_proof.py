"""End-to-end Seed Corpus Proof & Baseline Benchmark runner (Handoff §14)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

from workers.foundry.assembler import assemble_workspace
from workers.foundry.planner import build_composition_manifest
from workers.intelligence.dna_analyzer import analyze_repository
from workers.testing.integration_harness import run_integration_harness


def _resolve_immutable_commit(repo_path: Path) -> str:
    """Return the actual Git HEAD commit SHA, or a deterministic content hash if not a git repo."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        sha = proc.stdout.strip()
        if proc.returncode == 0 and len(sha) == 40:
            return sha
    except (OSError, subprocess.SubprocessError):
        pass

    digest = hashlib.sha256()
    for p in sorted(repo_path.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            digest.update(p.relative_to(repo_path).as_posix().encode("utf-8"))
            digest.update(p.read_bytes())
    return f"unversioned:{digest.hexdigest()[:16]}"


def run_seed_proof(
    *,
    seed_repos: dict[str, Path],
    output_root: Path,
    first_party_repos: set[str] | None = None,
    verified_test_repos: set[str] | None = None,
) -> dict[str, Any]:
    """Analyze seed repos, plan & assemble an inventory-ops proof app, and benchmark."""
    t0 = time.perf_counter()
    dna_reports: dict[str, dict[str, Any]] = {}
    candidates: list[dict[str, Any]] = []
    source_roots: dict[str, Path] = {}
    first_party = first_party_repos or set()
    verified_tests = verified_test_repos or set()

    for name, path in seed_repos.items():
        if not path.is_dir():
            continue
        commit_sha = _resolve_immutable_commit(path)
        dna = analyze_repository(path, name=name, commit_sha=commit_sha)
        dna_reports[name] = dna
        detected_lic = dna["identity"]["license"]
        effective_lic = (
            "first-party" if detected_lic == "unknown" and name in first_party else detected_lic
        )
        # Require actual test execution for L3 maturity; discovered-only tests cap at L2.
        if name in verified_tests and dna["quality"]["test_file_count"] > 0:
            maturity = "L3"
        elif dna["quality"]["test_file_count"] > 0:
            maturity = "L2"
        else:
            maturity = "L1"

        cap_name = f"{name}-core"
        source_roots[cap_name] = path
        candidates.append(
            {
                "name": cap_name,
                "languages": [lang.lower() for lang in dna["technology"]["languages"]]
                or ["python"],
                "license": effective_lic,
                "maturity": maturity,
                "source_commit": commit_sha,
            }
        )

    manifest = build_composition_manifest(
        project_name="inventory-ops-proof",
        requirements="Distribution & inventory operations app with RBAC, API, and tests",
        target_stack={"language": "python"},
        candidates=candidates,
    )
    assembled = assemble_workspace(
        manifest=manifest,
        output_root=output_root,
        source_roots=source_roots,
    )
    harness = run_integration_harness(Path(assembled["workspace_path"]))
    elapsed = round(time.perf_counter() - t0, 3)

    actual_reused = [
        c["capability_name"]
        for c in manifest["selected_capabilities"]
        if c["capability_name"] in source_roots
        and (Path(assembled["workspace_path"]) / "capabilities").is_dir()
    ]
    unexecuted_checks = [
        f"seed_repo_tests:{name}" for name in sorted(dna_reports) if name not in verified_tests
    ]

    return {
        "repos_analyzed": sorted(dna_reports.keys()),
        "manifest": manifest,
        "assembled": assembled,
        "integration": harness,
        "benchmark": {
            "measured_elapsed_seconds": elapsed,
            "elapsed_seconds": elapsed,
            "reused_capabilities": len(actual_reused),
            "planned_capabilities": len(manifest["selected_capabilities"]),
            "ready_for_promotion": harness["ready_for_promotion"],
            "unexecuted_checks": unexecuted_checks,
        },
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    res = run_seed_proof(seed_repos={"envior": root}, output_root=root / ".tmp_proof")
    print(json.dumps(res["benchmark"], indent=2))
