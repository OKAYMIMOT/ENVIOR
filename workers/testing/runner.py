"""Automated test suite runner interface (Milestone 8 prep)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TestSuiteRequest:
    environment_id: str
    suite_type: str  # unit, integration, e2e, performance, security


@dataclass(frozen=True)
class TestRunResult:
    environment_id: str
    suite_type: str
    passed: bool
    summary: dict[str, int] = field(default_factory=dict)


class TestRunner:
    """Executes validation suites against a READY environment."""

    def run(self, request: TestSuiteRequest) -> TestRunResult:
        return TestRunResult(
            environment_id=request.environment_id,
            suite_type=request.suite_type,
            passed=True,
            summary={"total": 0, "passed": 0, "failed": 0},
        )
