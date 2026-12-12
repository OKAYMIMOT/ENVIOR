"""Phase 1 PR J tests: test & runtime intelligence with isolated execution evidence."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.runtime_intelligence import evaluate_runtime_intelligence


def test_runtime_intelligence_distinguishes_discovered_vs_executed(tmp_path: Path) -> None:
    repo = tmp_path / "py_service"
    repo.mkdir()
    (repo / "tests").mkdir()
    (repo / "tests" / "test_math.py").write_text(
        "def test_add(): assert 1 + 1 == 2\n", encoding="utf-8"
    )

    # Discovery only -> caps maturity at L2 and records unrun_reason
    disc = evaluate_runtime_intelligence(repo, commit_sha="e" * 40, execute_tests=False)
    assert disc["commit_sha"] == "e" * 40
    assert disc["tests_discovered"] == 1
    assert disc["tests_executed"] is False
    assert disc["maturity_score"] == "L2"
    assert disc["unrun_reason"] == "execution_not_requested"

    # Executed inside isolated sandbox -> unlocks L3 with execution evidence
    ran = evaluate_runtime_intelligence(repo, commit_sha="e" * 40, execute_tests=True)
    assert ran["tests_executed"] is True
    assert ran["tests_passed"] is True
    assert ran["maturity_score"] == "L3"
    assert ran["execution"] is not None
    assert ran["execution"]["cleaned_up"] is True


def test_runtime_intelligence_reports_failed_tests_accurately(tmp_path: Path) -> None:
    repo = tmp_path / "broken_service"
    repo.mkdir()
    (repo / "test_fail.py").write_text("def test_fail(): assert 1 == 2\n", encoding="utf-8")

    ran = evaluate_runtime_intelligence(repo, commit_sha="f" * 40, execute_tests=True)
    assert ran["tests_executed"] is True
    assert ran["tests_passed"] is False
    assert ran["maturity_score"] == "L2"
