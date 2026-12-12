"""Tests for safe remote Git cloning and URL validation."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from workers.intelligence.repo_fetcher import staged_repo_clone, validate_git_url


def test_validate_git_url_allows_https_and_rejects_unsafe() -> None:
    assert validate_git_url("https://github.com/OKAYMIMOT/envior") == (
        "https://github.com/OKAYMIMOT/envior"
    )
    for bad in (
        "file:///etc/passwd",
        "ssh://git@github.com/org/repo.git",
        "https://github.com/org/repo;rm -rf /",
        "https://github.com/org/../secret",
    ):
        with pytest.raises(ValueError):
            validate_git_url(bad)


def test_staged_repo_clone_pins_sha_and_cleans_up(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def _fake_run(cmd: list[str], **_kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        if "clone" in cmd:
            Path(cmd[-1]).mkdir(parents=True, exist_ok=True)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="deadbeef9999\n", stderr="")

    monkeypatch.setattr(subprocess, "run", _fake_run)
    captured_dir: Path | None = None
    with staged_repo_clone("https://github.com/OKAYMIMOT/envior") as (repo_dir, sha):
        captured_dir = repo_dir
        assert repo_dir.is_dir()
        assert sha == "deadbeef9999"
        assert "core.hooksPath=/dev/null" in calls[0]

    assert captured_dir is not None
    assert not captured_dir.exists()
