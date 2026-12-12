"""Tests for Seed Corpus Proof & Baseline Benchmark."""

from __future__ import annotations

from pathlib import Path

from scripts.run_seed_proof import run_seed_proof


def test_seed_corpus_proof_end_to_end(tmp_path: Path) -> None:
    repo = tmp_path / "harborlight"
    repo.mkdir()
    (repo / "LICENSE").write_text("MIT", encoding="utf-8")
    (repo / "main.py").write_text("def run(): return True\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_ok.py").write_text("def test_ok(): assert True\n", encoding="utf-8")

    out = run_seed_proof(seed_repos={"harborlight": repo}, output_root=tmp_path / "out")
    assert out["repos_analyzed"] == ["harborlight"]
    assert out["benchmark"]["reused_capabilities"] == 1
    assert out["integration"]["ready_for_promotion"] is True
    # No placeholder commits; discovered-only tests cap at L2 and disclose unexecuted checks.
    decision = out["manifest"]["reuse_decisions"][0]
    assert decision["source_commit"] != "pinned-local"
    assert decision["source_commit"].startswith("unversioned:")
    assert decision["maturity"] == "L2"
    assert "seed_repo_tests:harborlight" in out["benchmark"]["unexecuted_checks"]

    # Verified test execution unlocks L3 maturity.
    out_verified = run_seed_proof(
        seed_repos={"harborlight": repo},
        output_root=tmp_path / "out_verified",
        verified_test_repos={"harborlight"},
    )
    assert out_verified["manifest"]["reuse_decisions"][0]["maturity"] == "L3"
    assert out_verified["benchmark"]["unexecuted_checks"] == []
