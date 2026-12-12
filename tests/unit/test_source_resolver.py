"""Phase 3 PR P tests: immutable source resolver with hash verification and traversal guards."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from workers.foundry.source_resolver import SourceResolutionError, resolve_capability_source


def test_source_resolver_verifies_hashes_notices_and_blocks_tampering(tmp_path: Path) -> None:
    repo = tmp_path / "repo_a"
    repo.mkdir()
    (repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    (repo / "billing").mkdir()
    src = repo / "billing" / "calc.py"
    src.write_text("def total(a, b): return a + b\n", encoding="utf-8")
    expected_sha = hashlib.sha256(src.read_bytes()).hexdigest()

    bundle = resolve_capability_source(
        capability_name="billing-calc",
        repo_root=repo,
        repo_url="https://github.com/org/repo_a",
        expected_commit="a" * 40,
        source_paths=["billing/calc.py"],
        expected_hashes={"billing/calc.py": expected_sha},
    )
    assert len(bundle.files) == 1
    assert bundle.files[0].sha256 == expected_sha
    assert bundle.files[0].origin_commit == "a" * 40
    assert len(bundle.license_notices) == 1

    # Tampered file hash is rejected
    src.write_text("def total(a, b): return 0\n", encoding="utf-8")
    with pytest.raises(SourceResolutionError, match="hash mismatch"):
        resolve_capability_source(
            capability_name="billing-calc",
            repo_root=repo,
            repo_url="https://github.com/org/repo_a",
            expected_commit="a" * 40,
            source_paths=["billing/calc.py"],
            expected_hashes={"billing/calc.py": expected_sha},
        )

    # Path traversal is rejected
    with pytest.raises(SourceResolutionError, match="traversal"):
        resolve_capability_source(
            capability_name="billing-calc",
            repo_root=repo,
            repo_url="https://github.com/org/repo_a",
            expected_commit="a" * 40,
            source_paths=["../outside.py"],
        )
