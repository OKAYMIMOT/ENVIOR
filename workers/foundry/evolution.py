"""Project Evolution Engine: dependency audit, duplicate detection, and safe refactor plans."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from workers.intelligence.dna_analyzer import analyze_repository
from workers.testing.security_gate import SecurityGate


def plan_project_evolution(repo_path: Path, *, project_name: str) -> dict[str, Any]:
    """Analyze an existing project and emit a safe, evidence-backed evolution plan."""
    if not repo_path.is_dir():
        raise ValueError(f"Repository path not found: {repo_path}")

    dna = analyze_repository(repo_path, name=project_name)
    gate = SecurityGate().run(repo_path)

    recommendations: list[dict[str, str]] = []
    if dna["quality"]["test_file_count"] == 0:
        recommendations.append(
            {
                "type": "testing",
                "priority": "HIGH",
                "action": "Add automated unit tests before refactoring any subsystem.",
            }
        )
    if dna["identity"]["license"] == "unknown":
        recommendations.append(
            {
                "type": "governance",
                "priority": "MEDIUM",
                "action": "Add an explicit LICENSE file for provenance tracking.",
            }
        )
    if not gate.passed:
        recommendations.append(
            {
                "type": "security",
                "priority": "CRITICAL",
                "action": f"Resolve {len(gate.findings)} security finding(s) before release.",
            }
        )

    return {
        "project_name": project_name,
        "dna_summary": dna["technology"],
        "security_passed": gate.passed,
        "finding_count": len(gate.findings),
        "recommendations": recommendations,
        "safe_to_refactor": gate.passed and dna["quality"]["test_file_count"] > 0,
    }
