"""Sidecar HTTP traffic capture (HAR) & deterministic replay for FDE repros."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class CapturedRequest:
    method: str
    url: str
    status: int
    headers: dict[str, str]
    body: str = ""


def build_har_capture(entries: list[CapturedRequest]) -> dict[str, Any]:
    """Serialize captured HTTP requests into a standard HAR 1.2 structure."""
    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "envior-traffic-tap", "version": "1.0"},
            "entries": [
                {
                    "startedDateTime": datetime.now(UTC).isoformat(),
                    "request": {
                        "method": e.method.upper(),
                        "url": e.url,
                        "headers": [{"name": k, "value": v} for k, v in e.headers.items()],
                        "postData": {"text": e.body} if e.body else {},
                    },
                    "response": {"status": e.status},
                }
                for e in entries
            ],
        }
    }


def replay_har(
    har: dict[str, Any],
    target_base_url: str,
    requester: Any,
) -> list[dict[str, Any]]:
    """Replay recorded HAR requests against `target_base_url` and compare status codes."""
    results: list[dict[str, Any]] = []
    for entry in har.get("log", {}).get("entries", []):
        req = entry.get("request", {})
        method = req.get("method", "GET")
        raw_url = str(req.get("url", "/"))
        path = "/" + raw_url.split("://", 1)[-1].split("/", 1)[-1] if "://" in raw_url else raw_url
        url = f"{target_base_url.rstrip('/')}{path}"
        expected = int(entry.get("response", {}).get("status", 200))
        actual = int(requester(method, url, req.get("postData", {}).get("text", "")))
        results.append(
            {
                "method": method,
                "url": url,
                "expected_status": expected,
                "actual_status": actual,
                "matched": expected == actual,
            }
        )
    return results


def sidecar_container_def(app_port: int, s3_bucket: str, slug: str) -> dict[str, Any]:
    """Return an ECS sidecar container definition for traffic capture."""
    return {
        "name": "traffic-tap",
        "image": "envoyproxy/envoy:v1.31-latest",
        "essential": False,
        "environment": [
            {"name": "TAP_UPSTREAM_PORT", "value": str(app_port)},
            {"name": "TAP_S3_BUCKET", "value": s3_bucket},
            {"name": "TAP_S3_KEY", "value": f"traffic/{slug}/capture.har.json"},
        ],
    }


def upload_har(har: dict[str, Any], slug: str, s3: Any, bucket: str) -> str:
    key = f"traffic/{slug}/capture.har.json"
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(har, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    return key
