"""Policy-as-Code Gate (CIS / SOC2 / NIST) for Dockerfiles and OpenTofu/Terraform IaC."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PolicyViolation:
    rule_id: str
    control: str  # e.g. CIS-4.1, SOC2-CC6.1, NIST-AC-6
    severity: str
    file: str
    message: str
    remediation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PolicyResult:
    passed: bool
    violations: tuple[PolicyViolation, ...] = field(default_factory=tuple)


def evaluate_policies(project_dir: Path) -> PolicyResult:
    """Evaluate deterministic CIS/SOC2/NIST policies against Dockerfiles and `.tf` files."""
    violations: list[PolicyViolation] = []

    for df in sorted(project_dir.rglob("Dockerfile*")):
        if not df.is_file():
            continue
        rel = df.relative_to(project_dir).as_posix()
        text = df.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^FROM\s+\S+:latest\b", text, re.MULTILINE | re.IGNORECASE):
            violations.append(
                PolicyViolation(
                    rule_id="DOCKER-NO-LATEST",
                    control="CIS-4.7",
                    severity="MEDIUM",
                    file=rel,
                    message="Base image uses mutable `:latest` tag.",
                    remediation="Pin an explicit version or digest (e.g. `python:3.12-slim`).",
                )
            )
        if not re.search(r"^USER\s+(?!root\b)\S+", text, re.MULTILINE):
            violations.append(
                PolicyViolation(
                    rule_id="DOCKER-NON-ROOT",
                    control="CIS-4.1",
                    severity="HIGH",
                    file=rel,
                    message="Container runs as root (missing non-root `USER`).",
                    remediation="Add `USER appuser` before `CMD`/`ENTRYPOINT`.",
                )
            )

    for tf in sorted(project_dir.rglob("*.tf")):
        if not tf.is_file():
            continue
        rel = tf.relative_to(project_dir).as_posix()
        text = tf.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"from_port\s*=\s*(22|3389)\b", text) and "0.0.0.0/0" in text:
            violations.append(
                PolicyViolation(
                    rule_id="TF-NO-PUBLIC-ADMIN-PORT",
                    control="SOC2-CC6.6",
                    severity="CRITICAL",
                    file=rel,
                    message="Admin port (22/3389) exposed to 0.0.0.0/0.",
                    remediation="Restrict `cidr_blocks` to VPN/bastion CIDR or remove ingress.",
                )
            )
        if '"*"' in text and re.search(r'"Action"\s*[:=]\s*"\*"', text):
            violations.append(
                PolicyViolation(
                    rule_id="TF-NO-IAM-WILDCARD",
                    control="NIST-AC-6",
                    severity="HIGH",
                    file=rel,
                    message="IAM policy grants wildcard `*` Action.",
                    remediation="Scope `Action` to least-privilege service permissions.",
                )
            )

    blocked = any(v.severity in ("CRITICAL", "HIGH") for v in violations)
    return PolicyResult(passed=not blocked, violations=tuple(violations))
