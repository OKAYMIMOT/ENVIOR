"""Section 15 tests: gap-driven OSS repository recommender."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.repo_recommender import recommend_next_repositories


def test_repo_recommender_identifies_agpl_gaps_and_recommends_permissive_repos() -> None:
    ingestion_root = Path(__file__).resolve().parents[2] / "knowledge" / "ingestion"
    res = recommend_next_repositories(ingestion_root)

    # AGPL-3.0 domains (paperless-ngx, plane, erpnext) are flagged as reuse gaps
    assert "document_management" in res["gap_domains"]
    assert "project_management" in res["gap_domains"]
    assert "inventory_erp" in res["gap_domains"]

    # Recommendations are strictly permissive and prioritize gap domains
    assert len(res["recommendations"]) >= 3
    top = res["recommendations"][0]
    assert top["fills_license_or_coverage_gap"] is True
    assert top["license"] in {"MIT", "Apache-2.0"}
