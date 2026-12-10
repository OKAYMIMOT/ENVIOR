"""Unified SecurityGate: SAST, secrets, container/IaC CVEs, SBOM, and live DAST."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SecurityFindingItem:
    id: str
    tool: str  # semgrep | gitleaks | trivy | nuclei
    severity: str  # CRITICAL | HIGH | MEDIUM | LOW
    title: str
    location: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SecurityGateResult:
    passed: bool
    findings: tuple[SecurityFindingItem, ...] = field(default_factory=tuple)
    sbom: dict[str, Any] = field(default_factory=dict)
    tools_executed: tuple[str, ...] = field(default_factory=tuple)

    def to_sarif(self) -> dict[str, Any]:
        return {
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "version": "2.1.0",
            "runs": [
                {
                    "tool": {"driver": {"name": "ENVIOR SecurityGate"}},
                    "results": [
                        {
                            "ruleId": f.id,
                            "level": "error" if f.severity in ("CRITICAL", "HIGH") else "warning",
                            "message": {"text": f"[{f.tool}] {f.title}"},
                            "locations": [
                                {"physicalLocation": {"artifactLocation": {"uri": f.location}}}
                            ],
                        }
                        for f in self.findings
                    ],
                }
            ],
        }


def diff_cves(
    baseline: list[dict[str, Any]], current: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Return only newly introduced CVEs (by `id`) not present in `baseline`."""
    seen = {str(item.get("id", "")) for item in baseline}
    return [item for item in current if str(item.get("id", "")) not in seen]


class SecurityGate:
    """Runs available scanners (Semgrep, Gitleaks, Trivy, Syft, Nuclei) deterministically."""

    def __init__(self, runner: Any = None) -> None:
        self._run = runner or _default_run

    def run(
        self,
        repo_path: Path,
        target_url: str | None = None,
        fail_on_severities: tuple[str, ...] = ("CRITICAL", "HIGH"),
    ) -> SecurityGateResult:
        findings: list[SecurityFindingItem] = []
        executed: list[str] = []
        sbom: dict[str, Any] = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.5",
            "components": [],
        }

        if shutil.which("gitleaks"):
            executed.append("gitleaks")
            res = self._run(
                ["gitleaks", "detect", "--source", str(repo_path), "--report-format", "json"]
            )
            for item in _parse_json_list(res):
                findings.append(
                    SecurityFindingItem(
                        id=str(item.get("RuleID", "GITLEAKS")),
                        tool="gitleaks",
                        severity="CRITICAL",
                        title=str(item.get("Description", "Secret detected")),
                        location=str(item.get("File", "")),
                    )
                )

        if shutil.which("semgrep"):
            executed.append("semgrep")
            res = self._run(["semgrep", "--config", "auto", "--json", str(repo_path)])
            data = _parse_json_dict(res)
            for item in data.get("results", []):
                sev = str(item.get("extra", {}).get("severity", "MEDIUM")).upper()
                findings.append(
                    SecurityFindingItem(
                        id=str(item.get("check_id", "SEMGREP")),
                        tool="semgrep",
                        severity="HIGH" if sev == "ERROR" else sev,
                        title=str(item.get("extra", {}).get("message", "SAST finding")),
                        location=str(item.get("path", "")),
                    )
                )

        if shutil.which("trivy"):
            executed.append("trivy")
            res = self._run(["trivy", "fs", "--format", "json", str(repo_path)])
            data = _parse_json_dict(res)
            for result in data.get("Results", []):
                for vuln in result.get("Vulnerabilities", []):
                    findings.append(
                        SecurityFindingItem(
                            id=str(vuln.get("VulnerabilityID", "TRIVY")),
                            tool="trivy",
                            severity=str(vuln.get("Severity", "MEDIUM")).upper(),
                            title=str(vuln.get("Title", "Vulnerability")),
                            location=str(result.get("Target", "")),
                        )
                    )

        if shutil.which("syft"):
            executed.append("syft")
            res = self._run(["syft", str(repo_path), "-o", "cyclonedx-json"])
            parsed = _parse_json_dict(res)
            if parsed:
                sbom = parsed

        if target_url and shutil.which("nuclei"):
            executed.append("nuclei")
            res = self._run(["nuclei", "-u", target_url, "-jsonl"])
            for line in res.splitlines():
                if not line.strip():
                    continue
                item = _parse_json_dict(line)
                if item:
                    findings.append(
                        SecurityFindingItem(
                            id=str(item.get("template-id", "NUCLEI")),
                            tool="nuclei",
                            severity=str(item.get("info", {}).get("severity", "MEDIUM")).upper(),
                            title=str(item.get("info", {}).get("name", "DAST finding")),
                            location=target_url,
                        )
                    )

        blocked = any(f.severity in fail_on_severities for f in findings)
        return SecurityGateResult(
            passed=not blocked,
            findings=tuple(findings),
            sbom=sbom,
            tools_executed=tuple(executed),
        )


def _default_run(cmd: list[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return res.stdout or ""


def _parse_json_dict(raw: str) -> dict[str, Any]:
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else {}
    except json.JSONDecodeError:
        return {}


def _parse_json_list(raw: str) -> list[dict[str, Any]]:
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except json.JSONDecodeError:
        return []
