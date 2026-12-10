"""Playwright visual E2E tester with failure-evidence capture and S3 upload."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ARTIFACT_BUCKET = os.environ.get("ENVIOR_ARTIFACT_BUCKET", "envior-artifacts-528965473467")


@dataclass
class VisualE2EResult:
    url: str
    passed: bool
    summary: str
    screenshots: list[str] = field(default_factory=list)
    artifact_keys: list[str] = field(default_factory=list)


def upload_artifacts(
    paths: list[str], prefix: str, bucket: str = ARTIFACT_BUCKET, client: Any = None
) -> list[str]:
    """Upload files to S3 under `prefix/`; returns the object keys."""
    if client is None:
        import boto3

        client = boto3.client("s3")
    keys = []
    for p in paths:
        key = f"{prefix.strip('/')}/{Path(p).name}"
        client.upload_file(p, bucket, key)
        keys.append(key)
    return keys


class VisualE2ETester:
    """Opens a preview URL in Chromium, checks the page, screenshots on failure."""

    def __init__(self, out_dir: Path, dry_run: bool = True, upload: bool = False) -> None:
        self.out_dir = out_dir
        self.dry_run = dry_run
        self.upload = upload

    def run(self, environment_id: str, url: str, expect_text: str | None = None) -> VisualE2EResult:
        if self.dry_run:
            return VisualE2EResult(url, True, f"Dry-run visual E2E passed for {url}.")
        from playwright.sync_api import sync_playwright

        self.out_dir.mkdir(parents=True, exist_ok=True)
        shot = self.out_dir / f"{environment_id}-failure.png"
        passed, summary = True, f"Page loaded: {url}"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            try:
                resp = page.goto(url, timeout=15000)
                if resp is None or resp.status >= 400:
                    raise AssertionError(f"HTTP {resp.status if resp else 'none'} from {url}")
                if expect_text and expect_text not in page.content():
                    raise AssertionError(f"Expected text not found: {expect_text!r}")
            except Exception as exc:  # noqa: BLE001
                passed, summary = False, str(exc)
                page.screenshot(path=str(shot))
            finally:
                browser.close()
        result = VisualE2EResult(url, passed, summary)
        if not passed:
            result.screenshots = [str(shot)]
            if self.upload:
                result.artifact_keys = upload_artifacts(result.screenshots, f"e2e/{environment_id}")
        return result
