"""Phase 2 PR N tests: deterministic, explainable capability discovery & search."""

from __future__ import annotations

from workers.intelligence.capability_search import search_capabilities


def test_deterministic_search_explains_selection_and_rejection() -> None:
    catalog = [
        {
            "name": "billing-api",
            "level": "subsystem",
            "summary": "Stripe invoice billing and subscription workflow",
            "languages": ["python"],
            "frameworks": ["fastapi"],
            "interfaces": ["/invoices", "/subscriptions"],
            "dependency_closure": ["pydantic", "stripe"],
            "workflows": ["invoicing"],
            "license": "MIT",
            "source_paths": ["billing/service.py"],
            "provenance": {"commit_sha": "a" * 40},
        },
        {
            "name": "legacy-agpl-billing",
            "level": "subsystem",
            "summary": "Legacy billing engine",
            "languages": ["python"],
            "frameworks": ["flask"],
            "interfaces": ["/invoices"],
            "dependency_closure": ["flask"],
            "workflows": ["invoicing"],
            "license": "AGPL-3.0",
            "source_paths": ["legacy/billing.py"],
            "provenance": {"commit_sha": "b" * 40},
        },
    ]

    res = search_capabilities(
        catalog,
        query="invoice billing",
        language="python",
        framework="fastapi",
        capability_type="subsystem",
        interface="/invoices",
        dependency="pydantic",
        workflow="invoicing",
        license_id="MIT",
    )

    assert len(res["selected"]) == 1
    hit = res["selected"][0]
    assert hit["name"] == "billing-api"
    assert hit["source_evidence"]["source_paths"] == ["billing/service.py"]
    assert any("matches license 'MIT'" in r for r in hit["matched_reasons"])

    assert len(res["rejected"]) == 1
    rej = res["rejected"][0]
    assert rej["name"] == "legacy-agpl-billing"
    assert any("license mismatch" in r for r in rej["rejection_reasons"])
    assert any("framework mismatch" in r for r in rej["rejection_reasons"])
