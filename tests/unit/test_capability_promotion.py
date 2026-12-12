"""Phase 4 PR V tests: capability promotion workflow, approval gate, deprecation, and revocation."""

from __future__ import annotations

from pathlib import Path

from workers.foundry.promotion import (
    deprecate_capability,
    evaluate_promotion_candidate,
    revoke_capability,
)


def test_promotion_blocks_untested_requires_approval_and_supports_lifecycle(tmp_path: Path) -> None:
    proj = tmp_path / "completed_proj"
    proj.mkdir()
    (proj / "LICENSE").write_text("MIT License", encoding="utf-8")
    (proj / "billing.py").write_text("def fee(x): return x * 0.05\n", encoding="utf-8")
    (proj / "test_billing.py").write_text(
        "from billing import fee\ndef test_fee(): assert fee(100) == 5.0\n",
        encoding="utf-8",
    )

    # Untested code cannot be promoted
    untested = evaluate_promotion_candidate(
        capability_name="billing-fee",
        project_dir=proj,
        source_paths=["billing.py"],
        license_id="MIT",
        repo_url="https://github.com/org/completed",
        commit_sha="a" * 40,
        run_tests=False,
        approved_by="miles",
    )
    assert untested["status"] == "rejected"

    # Tested without approval -> pending_approval
    pending = evaluate_promotion_candidate(
        capability_name="billing-fee",
        project_dir=proj,
        source_paths=["billing.py"],
        license_id="MIT",
        repo_url="https://github.com/org/completed",
        commit_sha="a" * 40,
        run_tests=True,
        approved_by=None,
    )
    assert pending["status"] == "pending_approval"

    # Tested + approved -> promoted with full provenance
    promoted = evaluate_promotion_candidate(
        capability_name="billing-fee",
        project_dir=proj,
        source_paths=["billing.py"],
        license_id="MIT",
        repo_url="https://github.com/org/completed",
        commit_sha="a" * 40,
        run_tests=True,
        approved_by="miles",
    )
    assert promoted["status"] == "promoted"
    assert len(promoted["provenance"]["files"]) == 1

    # Deprecation and revocation lifecycle
    dep = deprecate_capability(promoted, reason="superseded by v2")
    assert dep["status"] == "deprecated"
    rev = revoke_capability(dep, reason="CVE discovered")
    assert rev["status"] == "revoked"
