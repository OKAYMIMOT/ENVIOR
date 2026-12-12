"""Tests for SQS Async Job Worker and execution quotas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from workers.jobs.sqs_worker import (
    ExecutionQuota,
    archive_job_result,
    execute_job_message,
    poll_once,
    update_job_record,
)


class _FakeSqs:
    def __init__(self, messages: list[dict[str, Any]]) -> None:
        self._messages = messages
        self.deleted: list[str] = []

    def receive_message(self, **_kw: Any) -> dict[str, Any]:
        return {"Messages": self._messages}

    def delete_message(self, *, ReceiptHandle: str, **_kw: Any) -> None:
        self.deleted.append(ReceiptHandle)


def test_sqs_worker_executes_and_deletes(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("print('ok')\n", encoding="utf-8")
    sqs = _FakeSqs(
        [
            {
                "ReceiptHandle": "rh-1",
                "Body": json.dumps({"job_type": "repo_analyze", "target": str(tmp_path)}),
            }
        ]
    )
    outcomes = poll_once(sqs, "https://sqs.us-west-2.amazonaws.com/123/envior-prod-jobs")
    assert len(outcomes) == 1
    assert outcomes[0]["status"] == "SUCCEEDED"
    assert outcomes[0]["quota"]["outbound_egress"] == "deny"
    assert sqs.deleted == ["rh-1"]


def test_unsupported_job_type_fails_gracefully() -> None:
    out = execute_job_message({"job_type": "unknown"}, quota=ExecutionQuota(timeout_seconds=10))
    assert out["status"] == "FAILED"


def test_archive_job_result_uploads_to_s3() -> None:
    uploaded: dict[str, Any] = {}

    class _FakeS3:
        def put_object(self, **kw: Any) -> None:
            uploaded.update(kw)

    key = archive_job_result(_FakeS3(), "envior-artifacts", "job-42", {"status": "SUCCEEDED"})
    assert key == "jobs/job-42/result.json"
    assert uploaded["Bucket"] == "envior-artifacts"
    assert uploaded["Key"] == key


def test_update_job_record_syncs_status(tmp_path: Path) -> None:
    from sqlalchemy import create_engine, text

    db_file = tmp_path / "jobs.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    eng = create_engine(db_url)
    with eng.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE jobs (id TEXT PRIMARY KEY, status TEXT, "
                "artifact_refs_json TEXT, updated_at TEXT)"
            )
        )
        conn.execute(
            text("INSERT INTO jobs VALUES ('j-1', 'QUEUED', '[]', '')"),
        )
    eng.dispose()

    update_job_record(db_url, "j-1", status="SUCCEEDED", artifact_key="jobs/j-1/result.json")
    eng2 = create_engine(db_url)
    with eng2.connect() as conn:
        row = conn.execute(text("SELECT status, artifact_refs_json FROM jobs WHERE id='j-1'")).one()
    eng2.dispose()
    assert row[0] == "SUCCEEDED"
    assert "jobs/j-1/result.json" in row[1]
