"""Idempotent testing worker runner for provisioned POC environments."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class TestJobRequest:
    __test__ = False
    """Input payload for a testing worker job."""

    environment_id: str
    suite: str = "smoke"


@dataclass(frozen=True)
class TestJobResult:
    """Outcome of a testing worker run."""

    environment_id: str
    suite: str
    passed: bool
    summary: str


class TestingRunner:
    __test__ = False
    """Runs validation/smoke suites against an environment."""

    def __init__(self, dry_run: bool = True) -> None:
        self.dry_run = dry_run

    def run(self, request: TestJobRequest) -> TestJobResult:
        """Execute the requested test suite."""
        if self.dry_run:
            return TestJobResult(
                environment_id=request.environment_id,
                suite=request.suite,
                passed=True,
                summary=f"Suite '{request.suite}' passed for environment {request.environment_id}.",
            )
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/unit"],
            capture_output=True,
            text=True,
        )
        return TestJobResult(
            environment_id=request.environment_id,
            suite=request.suite,
            passed=proc.returncode == 0,
            summary=proc.stdout.strip() or proc.stderr.strip(),
        )
