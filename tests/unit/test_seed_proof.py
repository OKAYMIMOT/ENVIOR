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
