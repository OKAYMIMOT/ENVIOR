"""Security finding normalization and validation report generator (Milestones 9 & 11 prep)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SecurityFinding:
    scanner: str  # semgrep, gitleaks, trivy, owasp_zap
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    title: str
    location: str = ""


@dataclass(frozen=True)
class ValidationReport:
    environment_id: str
    passed: bool
    findings: list[SecurityFinding] = field(default_factory=list)


class ReportGenerator:
    """Aggregates security findings into a normalized validation report."""

    def generate(self, environment_id: str, findings: list[SecurityFinding]) -> ValidationReport:
        blocking = any(f.severity in {"CRITICAL", "HIGH"} for f in findings)
        return ValidationReport(
            environment_id=environment_id,
            passed=not blocking,
            findings=findings,
        )
