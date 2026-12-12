"""Isolated Integration Harness: run tests & SecurityGate inside an assembled workspace."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from workers.testing.security_gate import SecurityGate


def run_integration_harness(workspace_dir: Path, *, timeout_seconds: int = 60) -> dict[str, Any]:
    """Execute pytest and SecurityGate inside an isolated workspace directory."""
    if not workspace_dir.is_dir():
        raise ValueError(f"Workspace directory not found: {workspace_dir}")

    env = dict(os.environ)
    env["PYTHONPATH"] = str(workspace_dir)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=str(workspace_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    tests_passed = proc.returncode == 0
    gate_res = SecurityGate().run(workspace_dir)

    return {
        "workspace_path": str(workspace_dir),
        "tests_passed": tests_passed,
        "test_returncode": proc.returncode,
        "test_output": (proc.stdout + proc.stderr).strip()[:4000],
        "security_passed": gate_res.passed,
        "finding_count": len(gate_res.findings),
        "ready_for_promotion": tests_passed and gate_res.passed,
    }
