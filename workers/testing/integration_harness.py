"""Isolated Integration Harness: run tests & SecurityGate inside a disposable sandbox."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from workers.testing.sandbox import (
    IsolatedSandboxRunner,
    SandboxIsolationError,
    SandboxPolicy,
)
from workers.testing.security_gate import SecurityGate


def run_integration_harness(
    workspace_dir: Path,
    *,
    timeout_seconds: int = 60,
    policy: SandboxPolicy | None = None,
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Execute pytest in a fail-closed isolated sandbox and run SecurityGate."""
    if not workspace_dir.is_dir():
        raise ValueError(f"Workspace directory not found: {workspace_dir}")

    effective_policy = policy or SandboxPolicy(
        timeout_seconds=timeout_seconds,
        allow_network=False,
        backend="subprocess_restricted",
    )
    runner = IsolatedSandboxRunner(policy=effective_policy)
    try:
        exec_res = runner.run_pytest(workspace_dir, cancel_event=cancel_event)
    except SandboxIsolationError as exc:
        raise ValueError(f"Sandbox isolation failed (fail-closed): {exc}") from exc

    tests_passed = exec_res.passed
    gate_res = SecurityGate().run(workspace_dir)

    return {
        "workspace_path": str(workspace_dir),
        "tests_passed": tests_passed,
        "test_returncode": exec_res.returncode,
        "test_output": (exec_res.stdout + exec_res.stderr).strip()[:4000],
        "execution": exec_res.to_dict(),
        "security_passed": gate_res.passed,
        "finding_count": len(gate_res.findings),
        "ready_for_promotion": tests_passed and gate_res.passed,
    }
