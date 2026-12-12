"""Safe, hook-disabled shallow Git cloning into isolated staging with pinned commit SHA."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

_SAFE_HTTPS_GIT_URL = re.compile(r"^https://[A-Za-z0-9._\-]+(/[A-Za-z0-9._\-/]+)+(\.git)?$")


def validate_git_url(url: str) -> str:
    """Validate that a remote repository URL is a safe HTTPS Git URL."""
    cleaned = url.strip()
    if not _SAFE_HTTPS_GIT_URL.match(cleaned) or ".." in cleaned:
        raise ValueError(f"Unsupported or unsafe repository URL: {url}")
    return cleaned


@contextmanager
def staged_repo_clone(url: str, *, timeout: int = 60) -> Iterator[tuple[Path, str]]:
    """Shallow-clone a remote HTTPS Git repository into an isolated temp directory."""
    safe_url = validate_git_url(url)
    staging = Path(tempfile.mkdtemp(prefix="envior-stage-"))
    repo_dir = staging / "repo"
    try:
        subprocess.run(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "clone",
                "--depth",
                "1",
                "--no-tags",
                safe_url,
                str(repo_dir),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        sha_proc = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        commit_sha = sha_proc.stdout.strip() or "HEAD"
        yield repo_dir, commit_sha
    finally:
        shutil.rmtree(staging, ignore_errors=True)
