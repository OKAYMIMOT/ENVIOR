"""Unit tests for Phase 3: Policy-as-Code Gate (CIS / SOC2 / NIST)."""

from __future__ import annotations

from pathlib import Path

from workers.testing.policy_gate import evaluate_policies


def test_policy_gate_blocks_insecure_dockerfile_and_tf(tmp_path: Path) -> None:
    (tmp_path / "Dockerfile").write_text("FROM python:latest\nCMD ['python']\n", encoding="utf-8")
    (tmp_path / "sg.tf").write_text(
        'resource "aws_security_group" "bad" { from_port = 22 cidr_blocks = ["0.0.0.0/0"] }',
        encoding="utf-8",
    )
    res = evaluate_policies(tmp_path)
    assert res.passed is False
    ids = {v.rule_id for v in res.violations}
    assert {"DOCKER-NO-LATEST", "DOCKER-NON-ROOT", "TF-NO-PUBLIC-ADMIN-PORT"} <= ids


def test_policy_gate_passes_hardened_project(tmp_path: Path) -> None:
    (tmp_path / "Dockerfile").write_text(
        "FROM python:3.12-slim\nUSER appuser\nCMD ['python']\n", encoding="utf-8"
    )
    res = evaluate_policies(tmp_path)
    assert res.passed is True
    assert res.violations == ()


def test_repo_base_dockerfiles_pass_policy_gate() -> None:
    docker_dir = Path(__file__).resolve().parents[2] / "infrastructure" / "docker"
    res = evaluate_policies(docker_dir)
    assert res.passed is True
    assert res.violations == ()
