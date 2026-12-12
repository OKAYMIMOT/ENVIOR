"""Phase 4 PR V: Evidence-gated capability promotion, approval, deprecation, and revocation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from workers.foundry.source_resolver import resolve_capability_source
from workers.intelligence.quality_scoring import PERMISSIVE_LICENSES
from workers.testing.sandbox import IsolatedSandboxRunner, SandboxPolicy
from workers.testing.security_gate import SecurityGate


def evaluate_promotion_candidate(
    *,
    capability_name: str,
    project_dir: Path,
    source_paths: list[str],
    license_id: str,
    repo_url: str,
    commit_sha: str,
    run_tests: bool = True,
    approved_by: str | None = None,
) -> dict[str, Any]:
    """Validate a candidate capability from a completed project for catalog promotion.

    Untested generated code can NEVER become verified catalog content.
    Promotion requires passing isolated tests, clean security gate, clear permissive
    license, complete provenance, and explicit human approval.
    """
    bundle = resolve_capability_source(
        capability_name=capability_name,
        repo_root=project_dir,
        repo_url=repo_url,
        expected_commit=commit_sha,
        source_paths=source_paths,
    )

    blockers: list[str] = []
    if license_id not in PERMISSIVE_LICENSES:
        blockers.append(f"license '{license_id}' is not an approved permissive license")

    tests_executed = False
    tests_passed = False
    if run_tests:
        runner = IsolatedSandboxRunner(SandboxPolicy(backend="subprocess_restricted"))
        res = runner.run_pytest(project_dir)
        tests_executed = True
        tests_passed = res.passed
    if not tests_executed or not tests_passed:
        blockers.append("isolated test execution is required and must pass before promotion")

    gate = SecurityGate().run(project_dir)
    if not gate.passed:
        blockers.append("security gate did not pass")

    if blockers:
        status = "rejected"
    elif not approved_by:
        status = "pending_approval"
    else:
        status = "promoted"

    doc = (
        f"# Capability: {capability_name}\n\n"
        f"- **License:** `{license_id}`\n"
        f"- **Origin:** `{repo_url}` @ `{commit_sha}`\n"
        f"- **Files:** {', '.join(f'`{f.rel_path}`' for f in bundle.files)}\n"
    )

    return {
        "capability_name": capability_name,
        "status": status,
        "approved_by": approved_by,
        "blockers": blockers,
        "license": license_id,
        "tests_executed": tests_executed,
        "tests_passed": tests_passed,
        "security_passed": gate.passed,
        "documentation": doc,
        "provenance": {
            "repository": repo_url,
            "commit_sha": commit_sha,
            "files": bundle.to_manifest_entries(),
        },
        "updated_at": datetime.now(UTC).isoformat(),
    }


def deprecate_capability(record: dict[str, Any], *, reason: str) -> dict[str, Any]:
    """Mark a promoted capability as deprecated with an audit reason."""
    updated = dict(record)
    updated["status"] = "deprecated"
    updated["deprecation_reason"] = reason
    updated["updated_at"] = datetime.now(UTC).isoformat()
    return updated


def revoke_capability(record: dict[str, Any], *, reason: str) -> dict[str, Any]:
    """Revoke a capability from active reuse with an audit reason."""
    updated = dict(record)
    updated["status"] = "revoked"
    updated["revocation_reason"] = reason
    updated["updated_at"] = datetime.now(UTC).isoformat()
    return updated
