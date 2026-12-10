"""Unit tests for ultra-lean execution helpers."""

from __future__ import annotations

from pathlib import Path

from workers.provisioning.lean_ops import changed_files, compress_ai_context


def test_changed_files_returns_empty_for_non_git_dir(tmp_path: Path) -> None:
    assert changed_files(tmp_path) == []


def test_compress_ai_context_caps_and_strips_noise() -> None:
    tests = [{"name": f"test_{i}", "error": "x" * 500, "raw_log": "huge"} for i in range(15)]
    findings = [{"id": f"CVE-{i}", "severity": "HIGH", "file": "app.py"} for i in range(12)]
    out = compress_ai_context(tests, findings, max_items=3)
    assert out["failed_test_count"] == 15
    assert len(out["failed_tests"]) == 3
    assert "raw_log" not in out["failed_tests"][0]
    assert len(out["failed_tests"][0]["error"]) == 240
    assert out["finding_count"] == 12
    assert len(out["security_findings"]) == 3
