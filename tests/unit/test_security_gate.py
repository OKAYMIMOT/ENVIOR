"""Unit tests for Phase 2: SecurityGate, CVE diffing, and tamper-evident evidence bundles."""

from __future__ import annotations

import hashlib
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any

from workers.reporting.bundle import create_evidence_bundle
from workers.testing.security_gate import (
    SecurityFindingItem,
    SecurityGate,
    SecurityGateResult,
    diff_cves,
)


def test_diff_cves_returns_only_new_vulnerabilities() -> None:
    baseline = [{"id": "CVE-2024-0001", "severity": "HIGH"}]
    current = [
        {"id": "CVE-2024-0001", "severity": "HIGH"},
        {"id": "CVE-2026-9999", "severity": "CRITICAL"},
    ]
    diff = diff_cves(baseline, current)
    assert diff == [{"id": "CVE-2026-9999", "severity": "CRITICAL"}]


def test_security_gate_sarif_and_pass_fail(tmp_path: Path) -> None:
    gate = SecurityGate()
    res = gate.run(tmp_path)
    assert res.passed is True
    sarif = res.to_sarif()
    assert sarif["version"] == "2.1.0"

    failing = SecurityGateResult(
        passed=False,
        findings=(
            SecurityFindingItem(
                id="CVE-2026-1",
                tool="trivy",
                severity="CRITICAL",
                title="RCE in dep",
                location="requirements.txt",
            ),
        ),
    )
    assert failing.to_sarif()["runs"][0]["results"][0]["level"] == "error"


def test_evidence_bundle_includes_sha256sums_and_uploads_to_s3() -> None:
    class FakeS3:
        def __init__(self) -> None:
            self.puts: list[dict[str, Any]] = []

        def put_object(self, **kw: Any) -> dict[str, Any]:
            self.puts.append(kw)
            return {}

    s3 = FakeS3()
    raw, key = create_evidence_bundle(
        "harborlight",
        sarif={"version": "2.1.0", "runs": []},
        sbom={"bomFormat": "CycloneDX", "components": []},
        audit_events=[{"event": "deploy", "ok": True}],
        screenshots={"fail.png": b"PNGDATA"},
        s3=s3,
    )
    assert key == "bundles/harborlight/evidence-bundle.zip"
    assert len(s3.puts) == 1
    with zipfile.ZipFile(BytesIO(raw)) as zf:
        names = set(zf.namelist())
        assert {
            "security.sarif.json",
            "sbom.cyclonedx.json",
            "audit_events.json",
            "screenshots/fail.png",
            "SHA256SUMS.txt",
        } <= names
        sums = zf.read("SHA256SUMS.txt").decode("utf-8")
        expected = hashlib.sha256(zf.read("screenshots/fail.png")).hexdigest()
        assert f"{expected}  screenshots/fail.png" in sums
