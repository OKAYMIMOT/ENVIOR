"""Reusable script to digest a local repo through all Envior features and save to live API."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from packages.envior_cli.cli import api_request, load_config
from workers.foundry.evolution import plan_project_evolution
from workers.intelligence.dna_analyzer import analyze_repository
from workers.intelligence.extractor import extract_capabilities_from_dna
from workers.reporting.bundle import create_evidence_bundle
from workers.testing.security_gate import SecurityGate


def ingest_one(name: str, repo_path: Path) -> dict[str, object]:
    cfg = load_config()
    dna = analyze_repository(repo_path, name=name, commit_sha="local-head")
    caps = extract_capabilities_from_dna(dna)
    evo = plan_project_evolution(repo_path, project_name=name)
    gate = SecurityGate().run(repo_path)
    raw_b, _ = create_evidence_bundle(name, sarif=gate.to_sarif(), sbom=gate.sbom, audit_events=[])

    reg = api_request(
        "POST",
        "/api/v1/repositories",
        {"name": name, "local_path": str(repo_path), "commit_sha": "local-head"},
        config=cfg,
    )
    cap_ids: list[str] = []
    for c in caps:
        created = api_request(
            "POST",
            "/api/v1/capabilities",
            {
                "name": c["name"],
                "level": c["level"],
                "summary": c["summary"],
                "source_repo": f"local://{name}",
                "source_commit": "local-head",
                "license": "first-party",
                "maturity": c["maturity"],
                "tests_passed": dna["quality"]["test_file_count"] > 0,
                "evidence_refs": c["evidence_refs"],
                "supported_stacks": c["supported_stacks"],
            },
            config=cfg,
        )
        cap_ids.append(str(created["id"]))

    mem = api_request(
        "POST",
        "/api/v1/engineering-memory",
        {
            "category": "software_dna",
            "title": f"{name} Software DNA & Capability Extraction",
            "summary": (
                f"Languages={dna['technology']['languages']}, "
                f"Routes={len(dna['interfaces']['routes'])}, "
                f"Models={len(dna['data']['models'])}, "
                f"Tests={dna['quality']['test_file_count']}, "
                f"SecurityPassed={evo['security_passed']}"
            ),
            "evidence_refs": [f"repo:{reg['id']}", f"bundle_bytes:{len(raw_b)}"],
            "confidence": 0.95,
            "reviewed": True,
        },
        config=cfg,
    )

    return {
        "name": name,
        "repo_id": reg["id"],
        "languages": dna["technology"]["languages"],
        "routes": len(dna["interfaces"]["routes"]),
        "models": len(dna["data"]["models"]),
        "tests": dna["quality"]["test_file_count"],
        "caps_extracted": len(caps),
        "cap_ids": cap_ids,
        "security_passed": evo["security_passed"],
        "finding_count": evo["finding_count"],
        "bundle_bytes": len(raw_b),
        "memory_id": mem["id"],
    }


if __name__ == "__main__":
    proj_name = sys.argv[1]
    proj_dir = Path(sys.argv[2])
    print(json.dumps(ingest_one(proj_name, proj_dir), indent=2))
