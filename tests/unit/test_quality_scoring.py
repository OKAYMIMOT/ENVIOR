"""Phase 2 PR M tests: transparent 10-dimension capability quality & maturity scoring."""

from __future__ import annotations

from workers.intelligence.quality_scoring import score_capability_quality


def test_scoring_is_reproducible_and_popularity_cannot_compensate() -> None:
    # High popularity but missing license & test evidence -> low confidence, ineligible
    unverified_popular = {
        "name": "hyped-lib",
        "stars": 50000,
        "downloads": 10_000_000,
        "source_paths": ["hyped/core.py"],
        "license": "unknown",
    }
    s1 = score_capability_quality(unverified_popular)
    s2 = score_capability_quality(unverified_popular)
    assert s1 == s2
    assert s1["eligible_for_reuse"] is False
    assert s1["dimensions"]["analysis_confidence"] < 0.5
    assert "clear_license" in s1["missing_evidence"]
    assert "test_evidence" in s1["missing_evidence"]

    # Verified capability with passing tests, security scan, docs, and MIT license -> L4
    verified = {
        "name": "billing",
        "source_paths": ["billing/service.py", "billing/models.py"],
        "interfaces": [{"method": "POST", "path": "/invoices"}],
        "data_models": ["Invoice"],
        "dependency_closure": ["pydantic"],
        "test_evidence": ["tests/test_billing.py"],
        "tests_executed": True,
        "tests_passed": True,
        "security_executed": True,
        "critical_findings": 0,
        "has_docs": True,
        "license": "MIT",
    }
    sv = score_capability_quality(verified)
    assert sv["maturity"] == "L4"
    assert sv["eligible_for_reuse"] is True
    assert sv["dimensions"]["analysis_confidence"] == 1.0
    assert sv["missing_evidence"] == []
