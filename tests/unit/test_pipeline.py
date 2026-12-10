"""Tests for the build-and-test pipeline."""

from __future__ import annotations

import socket
from pathlib import Path

from tests.unit.test_builder import _manifest
from workers.pipeline import LocalProcessPreview, run_pipeline
from workers.provisioning.builder import PreviewManager
from workers.testing.visual_e2e import VisualE2ETester


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_pipeline_dry_run_passes(tmp_path: Path) -> None:
    r = run_pipeline(_manifest(), tmp_path, PreviewManager(True), VisualE2ETester(tmp_path))
    assert r.passed
    assert list(r.stages) == ["scaffold", "preview", "health", "visual_e2e"]


def test_pipeline_real_local_static_preview(tmp_path: Path) -> None:
    m = _manifest("static")
    m["build"]["port"] = _free_port()
    m["build"]["health_check_path"] = "/index.html"

    class StubTester(VisualE2ETester):
        """Fetches the real page over HTTP instead of launching a browser."""

        def run(self, environment_id, url, expect_text=None):  # type: ignore[no-untyped-def]
            import urllib.request

            from workers.testing.visual_e2e import VisualE2EResult

            body = urllib.request.urlopen(url, timeout=5).read().decode()  # noqa: S310
            return VisualE2EResult(url, "my-demo-app" in body, "fetched")

    r = run_pipeline(m, tmp_path, LocalProcessPreview(), StubTester(tmp_path))
    assert r.passed, r.stages


def test_pipeline_reports_failure_and_tears_down(tmp_path: Path) -> None:
    m = _manifest()
    del m["build"]
    r = run_pipeline(m, tmp_path, PreviewManager(True), VisualE2ETester(tmp_path))
    assert not r.passed
    assert "error" in r.stages
