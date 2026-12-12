"""Phase 1 PR I: Workflow, contract, event/job, and permission boundary analysis."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from workers.intelligence.snapshot import create_repository_snapshot

_STATE_TRANSITION_RE = re.compile(r"""\b(?:state|status)\s*=\s*['"]([a-zA-Z0-9_:-]+)['"]""")
_AUTH_BOUNDARY_RE = re.compile(
    r"""\b(require_permission|authorize_project_access|login_required|verify_hs256_jwt|Depends\([^)]*auth[^)]*\))"""
)
_ROLE_PERM_RE = re.compile(r"""\b(Role\.[A-Z_]+|Permission\.[A-Z_]+)\b""")
_OWNERSHIP_RE = re.compile(
    r"""\b(owner_id|tenant_id|organization_id|is_project_member|project_owner_id)\b"""
)
_EVENT_JOB_RE = re.compile(
    r"""\b(BackgroundTasks|celery\.task|enqueue|publish_event|emit_event|sqs|schedule)\b"""
)
_RESPONSE_MODEL_RE = re.compile(r"""response_model\s*=\s*([A-Za-z0-9_\[\]]+)""")


def analyze_workflows_and_permissions(
    repo_path: Path,
    *,
    commit_sha: str | None = None,
) -> dict[str, Any]:
    """Analyze workflows, state transitions, events/jobs, contracts, and permission boundaries."""
    snapshot = create_repository_snapshot(repo_path, commit_sha=commit_sha)
    root = repo_path.resolve()

    state_transitions: list[dict[str, str]] = []
    events_and_jobs: list[dict[str, str]] = []
    api_contracts: list[dict[str, str]] = []
    auth_boundaries: list[dict[str, str]] = []
    roles_and_permissions: set[str] = set()
    ownership_rules: list[dict[str, str]] = []

    for sf in snapshot.files:
        fpath = root / sf.path
        if fpath.suffix.lower() not in {".py", ".ts", ".tsx", ".js", ".jsx"}:
            continue
        text = fpath.read_text(encoding="utf-8", errors="ignore")

        for m in _STATE_TRANSITION_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            state_transitions.append(
                {
                    "target_state": m.group(1),
                    "confidence": "observed",
                    "evidence": f"{sf.path}:{line}",
                }
            )

        for m in _EVENT_JOB_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            events_and_jobs.append(
                {
                    "mechanism": m.group(1),
                    "confidence": "observed",
                    "evidence": f"{sf.path}:{line}",
                }
            )

        for m in _RESPONSE_MODEL_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            api_contracts.append(
                {
                    "response_model": m.group(1),
                    "confidence": "observed",
                    "evidence": f"{sf.path}:{line}",
                }
            )

        for m in _AUTH_BOUNDARY_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            auth_boundaries.append(
                {
                    "enforcement": m.group(1),
                    "confidence": "observed",
                    "evidence": f"{sf.path}:{line}",
                }
            )

        for m in _ROLE_PERM_RE.finditer(text):
            roles_and_permissions.add(m.group(1))

        for m in _OWNERSHIP_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            ownership_rules.append(
                {
                    "attribute": m.group(1),
                    "confidence": "inferred",
                    "evidence": f"{sf.path}:{line}",
                }
            )

    return {
        "snapshot_id": snapshot.snapshot_id,
        "commit_sha": snapshot.commit_sha,
        "state_transitions": state_transitions,
        "events_and_jobs": events_and_jobs,
        "api_contracts": api_contracts,
        "auth_boundaries": auth_boundaries,
        "roles_and_permissions": sorted(roles_and_permissions),
        "ownership_rules": ownership_rules,
    }
