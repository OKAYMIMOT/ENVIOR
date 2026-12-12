"""Phase 0 PR D tests: fail-closed security gates and preview reaper cleanup."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import reap_previews
from workers.testing.security_gate import SecurityGate


def test_missing_mandatory_scanners_block_promotion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("workers.testing.security_gate.shutil.which", lambda _tool: None)
    gate = SecurityGate(mandatory_scanners=("gitleaks", "trivy"))
    res = gate.run(tmp_path)

    assert res.passed is False
    assert res.findings == ()
    assert res.tools_executed == ()
    assert res.missing_mandatory_scanners == ("gitleaks", "trivy")
    assert res.scanner_status["gitleaks"] == "missing"
    assert res.scanner_status["trivy"] == "missing"
    assert res.scanner_status["nuclei"] == "skipped"


def test_scanner_failure_is_not_treated_as_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "workers.testing.security_gate.shutil.which",
        lambda tool: f"/usr/bin/{tool}" if tool == "gitleaks" else None,
    )

    def _crashing_runner(_cmd: list[str]) -> str:
        raise RuntimeError("gitleaks crashed")

    gate = SecurityGate(runner=_crashing_runner, mandatory_scanners=("gitleaks",))
    res = gate.run(tmp_path)

    assert res.passed is False
    assert "gitleaks" in res.failed_scanners
    assert res.scanner_status["gitleaks"] == "failed"
    assert "gitleaks" in res.missing_mandatory_scanners


def test_mandatory_scanners_pass_when_executed_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "workers.testing.security_gate.shutil.which",
        lambda tool: f"/usr/bin/{tool}" if tool in {"gitleaks", "trivy"} else None,
    )
    gate = SecurityGate(runner=lambda _cmd: "{}", mandatory_scanners=("gitleaks", "trivy"))
    res = gate.run(tmp_path)

    assert res.passed is True
    assert res.missing_mandatory_scanners == ()
    assert res.failed_scanners == ()
    assert res.scanner_status["gitleaks"] == "executed"
    assert res.scanner_status["trivy"] == "executed"


def test_reap_previews_skips_cleanly_when_aws_config_incomplete(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for var in ("ENVIOR_ECS_CLUSTER", "ENVIOR_ECS_SUBNETS", "ENVIOR_ECS_SG", "ENVIOR_ECR_REPO"):
        monkeypatch.delenv(var, raising=False)
    rc = reap_previews.main()
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["reaped"] == []
    assert "incomplete" in payload["skipped"]


def test_reap_previews_workflow_pins_pyyaml_and_boto3() -> None:
    wf = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "reap-previews.yml"
    content = wf.read_text(encoding="utf-8")
    assert "PyYAML==" in content
    assert "boto3==" in content
