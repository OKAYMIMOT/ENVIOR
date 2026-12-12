"""Phase 1 PR F tests: immutable repository snapshots, checksums, and nested licenses."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.snapshot import create_repository_snapshot


def test_snapshot_identity_reproducible_and_tracks_changes(tmp_path: Path) -> None:
    repo = tmp_path / "sample-repo"
    repo.mkdir()
    (repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    (repo / "app.py").write_text("print('v1')\n", encoding="utf-8")
    (repo / ".env").write_text("SECRET=123\n", encoding="utf-8")
    (repo / "node_modules").mkdir()
    (repo / "node_modules" / "pkg.js").write_text("module.exports = {}\n", encoding="utf-8")
    nested = repo / "packages" / "sub"
    nested.mkdir(parents=True)
    (nested / "LICENSE.txt").write_text("Apache License Version 2.0", encoding="utf-8")

    store = tmp_path / "snapshots"
    s1 = create_repository_snapshot(
        repo, repo_url="https://github.com/org/sample", commit_sha="a" * 40, store_dir=store
    )
    s2 = create_repository_snapshot(
        repo, repo_url="https://github.com/org/sample", commit_sha="a" * 40, store_dir=store
    )
    assert s1.snapshot_id == s2.snapshot_id
    assert s1.content_sha256 == s2.content_sha256
    assert (store / f"{s1.snapshot_id}.json").is_file()

    # Exclusions recorded with reasons
    excl = {e.path: e.reason for e in s1.excluded_files}
    assert excl[".env"] == "secret_file_excluded"
    assert excl["node_modules"] == "vendor_or_generated_dir"

    # Nested licenses tracked
    lics = {lic.path: lic.spdx_id for lic in s1.licenses}
    assert lics["LICENSE"] == "MIT"
    assert lics["packages/sub/LICENSE.txt"] == "Apache-2.0"

    # Changed commit creates a new revision without overwriting prior revision
    (repo / "app.py").write_text("print('v2')\n", encoding="utf-8")
    s3 = create_repository_snapshot(
        repo, repo_url="https://github.com/org/sample", commit_sha="b" * 40, store_dir=store
    )
    assert s3.snapshot_id != s1.snapshot_id
    assert (store / f"{s1.snapshot_id}.json").is_file()
    assert (store / f"{s3.snapshot_id}.json").is_file()
