"""Phase 4: Formal Capability Contract, Maturity (L0-L5), Scorecard & Hard Policy Gates."""

from __future__ import annotations

from typing import Any

VALID_LEVELS = {"component", "subsystem", "blueprint"}
VALID_MATURITY = {"L0", "L1", "L2", "L3", "L4", "L5"}
RESTRICTED_LICENSES = {"unknown", "gpl-3.0", "agpl-3.0", "proprietary-restricted"}


def compute_scorecard(
    *,
    license_name: str,
    maturity: str,
    tests_passed: bool,
    critical_findings: int,
    quarantined: bool,
    evidence_count: int,
) -> dict[str, Any]:
    """Compute a transparent capability scorecard with hard policy gates."""
    blockers: list[str] = []
    if quarantined:
        blockers.append("Capability is quarantined.")
    if license_name.strip().lower() in RESTRICTED_LICENSES:
        blockers.append(f"License '{license_name}' requires review or is blocked by policy.")
    if critical_findings > 0:
        blockers.append(f"{critical_findings} critical security finding(s) unresolved.")

    maturity_order = {"L0": 0, "L1": 20, "L2": 40, "L3": 65, "L4": 85, "L5": 100}
    dimensions = {
        "maturity_score": maturity_order.get(maturity, 0),
        "test_evidence_score": 100 if tests_passed else 0,
        "security_score": 100 if critical_findings == 0 else 0,
        "provenance_evidence_score": min(100, evidence_count * 25),
    }
    overall = round(sum(dimensions.values()) / len(dimensions), 1)
    return {
        "overall_score": overall,
        "dimensions": dimensions,
        "hard_gate_blockers": blockers,
        "reuse_allowed": len(blockers) == 0,
    }
