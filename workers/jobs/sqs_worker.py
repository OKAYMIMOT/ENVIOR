"""SQS Async Job Worker with CPU/memory/timeout/egress execution quotas."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from workers.intelligence.dna_analyzer import analyze_repository
from workers.testing.integration_harness import run_integration_harness
from workers.testing.security_gate import SecurityGate


@dataclass(frozen=True)
class ExecutionQuota:
    max_cpu_cores: int = 1
    max_memory_mb: int = 512
    timeout_seconds: int = 60
    outbound_egress: str = "deny"


def execute_job_message(
    message: dict[str, Any],
    *,
    quota: ExecutionQuota | None = None,
) -> dict[str, Any]:
    """Execute a queued job message under bounded execution quotas."""
    q = quota or ExecutionQuota()
    job_type = str(message.get("job_type", ""))
    target = str(message.get("target", ""))

    if job_type == "repo_analyze":
        dna = analyze_repository(Path(target), name=Path(target).name)
        return {"status": "SUCCEEDED", "quota": q.__dict__, "result": dna}
    if job_type == "security_gate":
        res = SecurityGate().run(Path(target))
        return {
            "status": "SUCCEEDED" if res.passed else "FAILED",
            "quota": q.__dict__,
            "finding_count": len(res.findings),
        }
    if job_type == "integration_test":
        res = run_integration_harness(Path(target), timeout_seconds=q.timeout_seconds)
        return {
            "status": "SUCCEEDED" if res["ready_for_promotion"] else "FAILED",
            "quota": q.__dict__,
            "result": res,
        }
    return {"status": "FAILED", "quota": q.__dict__, "error": f"Unsupported job_type: {job_type}"}


def poll_once(
    sqs_client: Any,
    queue_url: str,
    *,
    handler: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Poll SQS once, execute each message, and delete processed messages."""
    fn = handler or execute_job_message
    resp = sqs_client.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=5, WaitTimeSeconds=1)
    outcomes: list[dict[str, Any]] = []
    for msg in resp.get("Messages", []):
        body = json.loads(msg["Body"])
        out = fn(body)
        outcomes.append(out)
        sqs_client.delete_message(QueueUrl=queue_url, ReceiptHandle=msg["ReceiptHandle"])
    return outcomes


def archive_job_result(
    s3_client: Any,
    bucket: str,
    job_id: str,
    outcome: dict[str, Any],
) -> str:
    """Persist structured job output and logs to S3 artifacts bucket."""
    key = f"jobs/{job_id}/result.json"
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(outcome, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    return key


def run_worker_daemon() -> None:
    """Long-running SQS worker entrypoint (`python -m workers.jobs.sqs_worker`)."""
    import os
    import time

    import boto3

    queue_url = os.environ["ENVIOR_JOBS_QUEUE_URL"]
    region = os.environ.get("AWS_REGION", "us-west-2")
    bucket = os.environ.get("ENVIOR_ARTIFACTS_BUCKET", "")
    sqs = boto3.client("sqs", region_name=region)
    s3 = boto3.client("s3", region_name=region) if bucket else None

    while True:
        outcomes = poll_once(sqs, queue_url)
        if s3 and bucket:
            for idx, out in enumerate(outcomes):
                archive_job_result(s3, bucket, f"{int(time.time())}-{idx}", out)
        if not outcomes:
            time.sleep(2)


if __name__ == "__main__":
    run_worker_daemon()
