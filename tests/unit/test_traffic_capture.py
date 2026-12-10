"""Unit tests for Phase 4: Sidecar traffic capture (HAR) and deterministic replay."""

from __future__ import annotations

from typing import Any

from workers.provisioning.traffic_capture import (
    CapturedRequest,
    build_har_capture,
    replay_har,
    sidecar_container_def,
    upload_har,
)


def test_har_capture_replay_and_s3_upload() -> None:
    har = build_har_capture(
        [CapturedRequest(method="GET", url="http://old/health", status=200, headers={})]
    )
    results = replay_har(har, "http://patched", lambda m, u, b: 200)
    assert results == [
        {
            "method": "GET",
            "url": "http://patched/health",
            "expected_status": 200,
            "actual_status": 200,
            "matched": True,
        }
    ]

    class FakeS3:
        def __init__(self) -> None:
            self.keys: list[str] = []

        def put_object(self, **kw: Any) -> dict[str, Any]:
            self.keys.append(kw["Key"])
            return {}

    s3 = FakeS3()
    key = upload_har(har, "demo", s3, "envior-artifacts")
    assert key == "traffic/demo/capture.har.json"
    assert s3.keys == [key]
    sidecar = sidecar_container_def(8000, "envior-artifacts", "demo")
    assert sidecar["name"] == "traffic-tap"
