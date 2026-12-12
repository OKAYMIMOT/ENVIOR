"""Run-Through PR 5 tests: complete idea-to-deployed-product end-to-end proof."""

from __future__ import annotations

from pathlib import Path

from scripts.run_first_e2e_product_proof import execute_first_e2e_product_proof


def test_first_e2e_idea_to_product_proof(tmp_path: Path) -> None:
    envior_root = Path(__file__).resolve().parents[2]
    res = execute_first_e2e_product_proof(envior_root=envior_root, work_dir=tmp_path)
    assert res["status"] == "completed"
    assert res["approved_by"] == "miles"
    assert res["assembly"]["tests_passed"] is True
    assert len(res["assembly"]["independent_source_repos"]) == 2
    assert res["deployment"]["smoke_passed"] is True
    assert res["post_run"]["lesson_verified"] is True
    assert res["post_run"]["telemetry_snapshot"]["fabricated_data"] is False
