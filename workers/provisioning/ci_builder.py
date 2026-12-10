"""CI-driven preview image builder: S3 scaffold upload -> GitHub workflow_dispatch -> ECR poll."""

from __future__ import annotations

import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class CiBuildError(RuntimeError):
    """Raised when uploading, triggering, or waiting for a CI preview build fails."""


@dataclass(frozen=True)
class CiBuildConfig:
    artifacts_bucket: str = "envior-artifacts-528965473467"
    ecr_repo_name: str = "envior-previews"
    ecr_repo_url: str = ""
    github_repo: str = "OKAYMIMOT/envior"
    github_workflow: str = "build-preview.yml"
    github_ref: str = "main"
    github_pat_secret_id: str = "envior/prod/github-preview-pat"
    region: str = "us-west-2"
    poll_interval_seconds: float = 5.0
    poll_timeout_seconds: float = 300.0

    @classmethod
    def from_env(cls) -> CiBuildConfig:
        ecr_url = os.environ.get("ENVIOR_PREVIEW_ECR_URL", "")
        repo_name = ecr_url.rsplit("/", 1)[-1] if "/" in ecr_url else "envior-previews"
        return cls(
            artifacts_bucket=os.environ.get(
                "ENVIOR_ARTIFACTS_BUCKET", "envior-artifacts-528965473467"
            ),
            ecr_repo_name=repo_name,
            ecr_repo_url=ecr_url,
            github_repo=os.environ.get("ENVIOR_GITHUB_REPO", "OKAYMIMOT/envior"),
            github_workflow=os.environ.get("ENVIOR_PREVIEW_WORKFLOW", "build-preview.yml"),
            github_ref=os.environ.get("ENVIOR_GITHUB_REF", "main"),
            github_pat_secret_id=os.environ.get(
                "ENVIOR_GITHUB_PAT_SECRET_ID", "envior/prod/github-preview-pat"
            ),
            region=os.environ.get("AWS_REGION", "us-west-2"),
            poll_interval_seconds=float(os.environ.get("ENVIOR_ECR_POLL_INTERVAL", "5")),
            poll_timeout_seconds=float(os.environ.get("ENVIOR_ECR_POLL_TIMEOUT", "300")),
        )


def zip_directory(root: Path) -> bytes:
    """Pack a scaffold directory into an in-memory zip archive."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                zf.write(path, arcname=path.relative_to(root).as_posix())
    return buf.getvalue()


def compute_scaffold_hash(project_dir: Path, manifest: dict[str, Any] | None = None) -> str:
    """Return a deterministic content-addressed tag `sha-<12hex>` for a scaffold + manifest."""
    h = hashlib.sha256()
    if manifest is not None:
        h.update(json.dumps(manifest, sort_keys=True).encode("utf-8"))
    for path in sorted(project_dir.rglob("*")):
        if path.is_file():
            h.update(path.relative_to(project_dir).as_posix().encode("utf-8"))
            h.update(path.read_bytes())
    return f"sha-{h.hexdigest()[:12]}"


class CiPreviewImageBuilder:
    """Uploads a scaffold zip to S3, dispatches GitHub Actions, and polls ECR for the image."""

    def __init__(
        self,
        config: CiBuildConfig,
        s3: Any = None,
        ecr: Any = None,
        secretsmanager: Any = None,
        http_post: Any = None,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self.cfg = config
        if s3 is None or ecr is None or secretsmanager is None:
            import boto3

            s3 = s3 or boto3.client("s3", region_name=config.region)
            ecr = ecr or boto3.client("ecr", region_name=config.region)
            secretsmanager = secretsmanager or boto3.client(
                "secretsmanager", region_name=config.region
            )
        self.s3 = s3
        self.ecr = ecr
        self.secrets = secretsmanager
        self._http_post = http_post or _default_http_post
        self._sleep = sleep_fn

    def _get_github_pat(self) -> str:
        env_pat = os.environ.get("ENVIOR_GITHUB_PAT", "").strip()
        if env_pat:
            return env_pat
        resp = self.secrets.get_secret_value(SecretId=self.cfg.github_pat_secret_id)
        secret_str = str(resp.get("SecretString", "")).strip()
        if not secret_str:
            raise CiBuildError(f"GitHub PAT secret '{self.cfg.github_pat_secret_id}' is empty.")
        if secret_str.startswith("{"):
            data = json.loads(secret_str)
            token = str(data.get("token") or data.get("pat") or "").strip()
            if token:
                return token
        return secret_str

    def upload_scaffold(self, project_dir: Path, slug: str) -> str:
        ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        key = f"previews/scaffolds/{slug}-{ts}.zip"
        payload = zip_directory(project_dir)
        self.s3.put_object(
            Bucket=self.cfg.artifacts_bucket,
            Key=key,
            Body=payload,
            ContentType="application/zip",
        )
        return key

    def dispatch_workflow(self, s3_key: str, image_tag: str) -> None:
        pat = self._get_github_pat()
        url = (
            f"https://api.github.com/repos/{self.cfg.github_repo}"
            f"/actions/workflows/{self.cfg.github_workflow}/dispatches"
        )
        body = {
            "ref": self.cfg.github_ref,
            "inputs": {
                "s3_bucket": self.cfg.artifacts_bucket,
                "s3_key": s3_key,
                "image_tag": image_tag,
            },
        }
        headers = {
            "Authorization": f"Bearer {pat}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        status = self._http_post(url, body, headers)
        if status not in (200, 201, 204):
            raise CiBuildError(f"GitHub workflow_dispatch failed with HTTP {status}")

    def image_exists(self, image_tag: str) -> bool:
        """Return True if `image_tag` already exists in ECR (cache hit)."""
        try:
            resp = self.ecr.describe_images(
                repositoryName=self.cfg.ecr_repo_name,
                imageIds=[{"imageTag": image_tag}],
            )
            return bool(resp.get("imageDetails"))
        except Exception as exc:
            name = type(exc).__name__
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            if name == "ImageNotFoundException" or code == "ImageNotFoundException":
                return False
            raise CiBuildError(f"ECR cache check error: {exc}") from exc

    def wait_for_image(self, image_tag: str) -> str:
        deadline = time.monotonic() + self.cfg.poll_timeout_seconds
        while True:
            if self.image_exists(image_tag):
                return f"{self.cfg.ecr_repo_url}:{image_tag}"
            if time.monotonic() >= deadline:
                raise CiBuildError(
                    f"Timed out waiting for ECR image {self.cfg.ecr_repo_name}:{image_tag}"
                )
            self._sleep(self.cfg.poll_interval_seconds)

    def build_and_push(
        self,
        project_dir: Path,
        slug: str,
        image_tag: str | None = None,
        manifest: dict[str, Any] | None = None,
    ) -> str:
        tag = image_tag or compute_scaffold_hash(project_dir, manifest)
        if self.image_exists(tag):
            return f"{self.cfg.ecr_repo_url}:{tag}"
        s3_key = self.upload_scaffold(project_dir, slug)
        self.dispatch_workflow(s3_key, tag)
        return self.wait_for_image(tag)


def _default_http_post(url: str, body: dict[str, Any], headers: dict[str, str]) -> int:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return int(resp.status)
    except urllib.error.HTTPError as exc:
        raise CiBuildError(f"GitHub API HTTP {exc.code}: {exc.reason}") from exc
