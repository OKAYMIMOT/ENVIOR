"""Phase 3 PR Q tests: actual multi-repo source reuse and hash-verified assembly manifest."""

from __future__ import annotations

from pathlib import Path

import pytest

from workers.foundry.real_reuse import assemble_with_real_reuse
from workers.foundry.source_resolver import ResolvedSourceBundle, resolve_capability_source


def test_real_reuse_from_two_independent_repos_and_rejects_placeholders(tmp_path: Path) -> None:
    repo_a = tmp_path / "repo_auth"
    repo_a.mkdir()
    (repo_a / "LICENSE").write_text("MIT License", encoding="utf-8")
    (repo_a / "auth.py").write_text("def check_token(t): return t == 'valid'\n", encoding="utf-8")

    repo_b = tmp_path / "repo_billing"
    repo_b.mkdir()
    (repo_b / "LICENSE").write_text("Apache License 2.0", encoding="utf-8")
    (repo_b / "pricing.py").write_text("def calc_price(qty): return qty * 10\n", encoding="utf-8")

    b_a = resolve_capability_source(
        capability_name="auth-check",
        repo_root=repo_a,
        repo_url="https://github.com/org/repo-auth",
        expected_commit="a" * 40,
        source_paths=["auth.py"],
    )
    b_b = resolve_capability_source(
        capability_name="billing-pricing",
        repo_root=repo_b,
        repo_url="https://github.com/org/repo-billing",
        expected_commit="b" * 40,
        source_paths=["pricing.py"],
    )

    manifest = assemble_with_real_reuse(
        project_name="multi-repo-app",
        bundles=[b_a, b_b],
        output_root=tmp_path / "out",
        adapters=["auth-to-billing"],
        config_files={"config/app.json": '{"env": "test"}\n'},
    )

    assert len(manifest["independent_source_repos"]) == 2
    assert len(manifest["reused_files"]) == 2
    assert len(manifest["adapted_files"]) == 1
    assert len(manifest["config_files"]) == 1
    assert len(manifest["license_notices"]) == 2
    assert (Path(manifest["workspace_path"]) / "assembly.manifest.json").is_file()

    # Empty/placeholder bundle is rejected
    empty = ResolvedSourceBundle(
        capability_name="fake-stub",
        origin_repo="https://github.com/org/empty",
        origin_commit="c" * 40,
        files=(),
    )
    with pytest.raises(ValueError, match="Placeholder"):
        assemble_with_real_reuse(
            project_name="bad-app", bundles=[empty], output_root=tmp_path / "out2"
        )
