"""Phase 2 PR M: Transparent, reproducible 10-dimension capability quality & maturity scoring."""

from __future__ import annotations

from typing import Any

PERMISSIVE_LICENSES: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "first-party"}
)
BLOCKED_LICENSES: frozenset[str] = frozenset({"AGPL-3.0", "GPL-3.0", "SSPL-1.0"})


def score_capability_quality(capability: dict[str, Any]) -> dict[str, Any]:
    """Compute a transparent, reproducible 10-dimension quality & maturity scorecard.

    Popularity metrics (e.g. stars, downloads) are intentionally ignored and cannot
    compensate for missing test, security, or license evidence.
    """
    missing_evidence: list[str] = []

    interfaces = capability.get("interfaces", [])
    models = capability.get("data_models", [])
    source_paths = capability.get("source_paths", [])
    deps = capability.get("dependency_closure", [])
    tests_executed = bool(capability.get("tests_executed", False))
    tests_passed = bool(capability.get("tests_passed", False))
    test_evidence = capability.get("test_evidence", [])
    security_executed = bool(capability.get("security_executed", False))
    critical_findings = int(capability.get("critical_findings", 0))
    has_docs = bool(capability.get("has_docs", False))
    required_config = capability.get("required_config", [])
    license_id = str(capability.get("license", "unknown"))

    # 1. Functional completeness
    functional_completeness = min(10.0, 2.0 * len(source_paths) + 2.0 * len(interfaces))
    if not source_paths:
        missing_evidence.append("source_paths")

    # 2. Test evidence
    if tests_executed and tests_passed:
        test_score = 10.0
    elif test_evidence:
        test_score = 4.0
        missing_evidence.append("executed_test_results")
    else:
        test_score = 0.0
        missing_evidence.append("test_evidence")

    # 3. Security evidence
    if security_executed and critical_findings == 0:
        security_score = 10.0
    elif security_executed and critical_findings > 0:
        security_score = 0.0
    else:
        security_score = 2.0
        missing_evidence.append("security_scan_execution")

    # 4. Interface stability
    interface_stability = 8.0 if interfaces else 2.0
    if not interfaces:
        missing_evidence.append("interfaces")

    # 5. Dependency health
    dependency_health = max(2.0, 10.0 - 0.5 * len(deps))

    # 6. Documentation
    documentation = 8.0 if has_docs else 2.0
    if not has_docs:
        missing_evidence.append("documentation")

    # 7. Portability
    portability = max(2.0, 10.0 - 1.0 * len(required_config))

    # 8. License clarity
    if license_id in PERMISSIVE_LICENSES:
        license_clarity = 10.0
    elif license_id in BLOCKED_LICENSES:
        license_clarity = 0.0
    else:
        license_clarity = 1.0
        missing_evidence.append("clear_license")

    # 9. Reuse potential
    reuse_potential = round(
        (functional_completeness + interface_stability + portability + license_clarity) / 4.0, 2
    )

    # 10. Analysis confidence (reduced by each missing evidence category)
    confidence = round(max(0.1, 1.0 - 0.15 * len(missing_evidence)), 2)

    dimensions = {
        "functional_completeness": round(functional_completeness, 2),
        "test_evidence": round(test_score, 2),
        "security_evidence": round(security_score, 2),
        "interface_stability": round(interface_stability, 2),
        "dependency_health": round(dependency_health, 2),
        "documentation": round(documentation, 2),
        "portability": round(portability, 2),
        "license_clarity": round(license_clarity, 2),
        "reuse_potential": round(reuse_potential, 2),
        "analysis_confidence": confidence,
    }

    overall = round(
        sum(v for k, v in dimensions.items() if k != "analysis_confidence") / 9.0,
        2,
    )

    # Maturity & eligibility strictly gated on evidence
    if license_id in BLOCKED_LICENSES or critical_findings > 0:
        maturity = "L0"
        eligible = False
    elif (
        tests_executed and tests_passed and security_executed and license_id in PERMISSIVE_LICENSES
    ):
        maturity = "L4" if (has_docs and models) else "L3"
        eligible = True
    elif test_evidence and license_id in PERMISSIVE_LICENSES:
        maturity = "L2"
        eligible = True
    else:
        maturity = "L1"
        eligible = False

    return {
        "overall_score": overall,
        "maturity": maturity,
        "eligible_for_reuse": eligible,
        "dimensions": dimensions,
        "missing_evidence": missing_evidence,
    }
