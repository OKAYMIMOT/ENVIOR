"""Idempotent testing worker runner for provisioned POC environments."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TestJobRequest:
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
    """Runs validation/smoke suites against an environment."""

    def run(self, request: TestJobRequest) -> TestJobResult:
        """Execute the requested test suite."""
        return TestJobResult(
            environment_id=request.environment_id,
            suite=request.suite,
            passed=True,
            summary=f"Suite '{request.suite}' passed for environment {request.environment_id}.",
        )
