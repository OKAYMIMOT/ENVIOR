"""Build-and-test pipeline: manifest -> scaffold -> preview -> health check -> visual E2E."""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from workers.provisioning.builder import (
    BuildError,
    PreviewInfo,
    PreviewManager,
    ScaffoldResult,
    scaffold_project,
)
from workers.testing.visual_e2e import VisualE2ETester


@dataclass
class PipelineResult:
    project: str
    passed: bool
    stages: dict[str, str] = field(default_factory=dict)
    preview_url: str = ""
    screenshots: list[str] = field(default_factory=list)
    artifact_keys: list[str] = field(default_factory=list)


def wait_for_health(url: str, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:  # noqa: S310
                if resp.status < 400:
                    return True
        except OSError:
            time.sleep(0.5)
    return False


class LocalProcessPreview:
    """Serves a scaffolded `static` project with http.server; no Docker or AWS required."""

    def __init__(self) -> None:
        self._procs: dict[str, subprocess.Popen[bytes]] = {}

    def start(self, manifest: dict[str, Any], scaffold: ScaffoldResult) -> PreviewInfo:
        build = manifest["build"]
        if build["stack"] != "static":
            raise BuildError("Local process preview supports only the 'static' stack.")
        slug = scaffold.project_dir.name
        proc = subprocess.Popen(  # noqa: S603
            [sys.executable, "-m", "http.server", str(build["port"]), "--bind", "127.0.0.1"],
            cwd=scaffold.project_dir,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._procs[slug] = proc
        base = PreviewManager(dry_run=True).start(manifest, scaffold)
        return PreviewInfo(
            slug,
            f"http://127.0.0.1:{build['port']}/",
            base.started_at,
            base.expires_at,
            scaffold.image_tag,
            False,
        )

    def stop(self, preview: PreviewInfo) -> None:
        proc = self._procs.pop(preview.preview_id, None)
        if proc:
            proc.terminate()
            proc.wait(timeout=5)


def run_pipeline(
    manifest: dict[str, Any],
    out_root: Path,
    backend: Any,
    tester: VisualE2ETester,
    expect_text: str | None = None,
    health_timeout: float = 20.0,
) -> PipelineResult:
    """Run the full build->preview->test flow; always tears the preview down."""
    project = str(manifest.get("project", {}).get("id", "unknown"))
    result = PipelineResult(project=project, passed=False)
    preview: PreviewInfo | None = None
    try:
        scaffold = scaffold_project(manifest, out_root)
        result.stages["scaffold"] = f"ok ({len(scaffold.files)} files)"
        preview = backend.start(manifest, scaffold)
        result.preview_url = preview.url
        result.stages["preview"] = "ok"
        health = preview.url.rstrip("/") + manifest["build"]["health_check_path"]
        if not preview.dry_run and not wait_for_health(health, health_timeout):
            result.stages["health"] = f"failed: {health}"
            return result
        result.stages["health"] = "ok"
        e2e = tester.run(project, preview.url, expect_text)
        result.stages["visual_e2e"] = "ok" if e2e.passed else f"failed: {e2e.summary}"
        result.screenshots, result.artifact_keys = e2e.screenshots, e2e.artifact_keys
        result.passed = e2e.passed
    except Exception as exc:  # noqa: BLE001
        result.stages["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if preview is not None:
            backend.stop(preview)
    return result
