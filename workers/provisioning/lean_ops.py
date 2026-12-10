"""Ultra-lean execution helpers: diff-only file filtering and compressed AI context."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def changed_files(repo_path: Path, base_ref: str = "HEAD") -> list[str]:
    """Return relative paths of files changed against `base_ref` (empty list if clean/non-git)."""
    if not (repo_path / ".git").exists():
        return []
    res = subprocess.run(
        ["git", "-C", str(repo_path), "diff", "--name-only", base_ref],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def compress_ai_context(
    failed_tests: list[dict[str, Any]] | None = None,
    security_findings: list[dict[str, Any]] | None = None,
    max_items: int = 10,
) -> dict[str, Any]:
    """Compress raw test/security outputs into a minimal structured JSON payload for LLM triage."""
    tests = [
        {
            "name": str(t.get("name", ""))[:120],
            "error": str(t.get("error", ""))[:240],
        }
        for t in (failed_tests or [])[:max_items]
    ]
    findings = [
        {
            "id": str(f.get("id", f.get("rule_id", ""))),
            "severity": str(f.get("severity", "unknown")),
            "file": str(f.get("file", f.get("component", "")))[:120],
        }
        for f in (security_findings or [])[:max_items]
    ]
    return {
        "failed_test_count": len(failed_tests or []),
        "failed_tests": tests,
        "finding_count": len(security_findings or []),
        "security_findings": findings,
    }
