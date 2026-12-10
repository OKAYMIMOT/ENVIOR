"""Unit tests for CiPreviewImageBuilder (S3 upload -> workflow_dispatch -> ECR poll)."""

from __future__ import annotations

import zipfile
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest

from workers.provisioning.ci_builder import (
    CiBuildConfig,
    CiBuildError,
    CiPreviewImageBuilder,
    zip_directory,
)


class FakeS3:
    def __init__(self) -> None:
        self.uploads: list[dict[str, Any]] = []

    def put_object(self, **kw: Any) -> dict[str, Any]:
        self.uploads.append(kw)
        return {}


class FakeSecrets:
    def __init__(self, secret: str = "ghp_test_token") -> None:
        self.secret = secret

    def get_secret_value(self, **kw: Any) -> dict[str, Any]:
        return {"SecretString": self.secret}


class ImageNotFoundException(Exception):
    pass


class FakeEcr:
    def __init__(self, miss_count: int = 1) -> None:
        self.miss_count = miss_count
        self.calls = 0

    def describe_images(self, **kw: Any) -> dict[str, Any]:
        self.calls += 1
        if self.calls <= self.miss_count:
            raise ImageNotFoundException("not yet")
        return {"imageDetails": [{"imageTags": [kw["imageIds"][0]["imageTag"]]}]}


def test_zip_directory_packs_nested_files(tmp_path: Path) -> None:
    (tmp_path / "Dockerfile").write_text("FROM nginx:alpine\n", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "index.html").write_text("<h1>hi</h1>", encoding="utf-8")
    raw = zip_directory(tmp_path)
    with zipfile.ZipFile(BytesIO(raw)) as zf:
        assert sorted(zf.namelist()) == ["Dockerfile", "sub/index.html"]


def test_ci_builder_uploads_dispatches_and_polls_ecr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ENVIOR_GITHUB_PAT", raising=False)
    (tmp_path / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")

    s3, ecr, secrets = FakeS3(), FakeEcr(miss_count=2), FakeSecrets()
    dispatches: list[tuple[str, dict[str, Any], dict[str, str]]] = []

    def fake_post(url: str, body: dict[str, Any], headers: dict[str, str]) -> int:
        dispatches.append((url, body, headers))
        return 204

    cfg = CiBuildConfig(
        artifacts_bucket="envior-artifacts-test",
        ecr_repo_name="envior-previews",
        ecr_repo_url="528965473467.dkr.ecr.us-west-2.amazonaws.com/envior-previews",
        poll_interval_seconds=0.0,
        poll_timeout_seconds=10.0,
    )
    builder = CiPreviewImageBuilder(
        cfg, s3=s3, ecr=ecr, secretsmanager=secrets, http_post=fake_post, sleep_fn=lambda _: None
    )
    image = builder.build_and_push(tmp_path, "hello-app", image_tag="hello-1")
    assert image == "528965473467.dkr.ecr.us-west-2.amazonaws.com/envior-previews:hello-1"
    assert len(s3.uploads) == 1
    assert s3.uploads[0]["Bucket"] == "envior-artifacts-test"
    assert s3.uploads[0]["Key"].startswith("previews/scaffolds/hello-app-")
    assert len(dispatches) == 1
    assert dispatches[0][1]["inputs"]["image_tag"] == "hello-1"
    assert dispatches[0][2]["Authorization"] == "Bearer ghp_test_token"
    assert ecr.calls == 3


def test_ci_builder_raises_on_dispatch_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENVIOR_GITHUB_PAT", "ghp_env_token")
    cfg = CiBuildConfig(ecr_repo_url="123.dkr.ecr.us-west-2.amazonaws.com/envior-previews")
    builder = CiPreviewImageBuilder(
        cfg,
        s3=FakeS3(),
        ecr=FakeEcr(miss_count=0),
        secretsmanager=FakeSecrets(),
        http_post=lambda *_: 403,
        sleep_fn=lambda _: None,
    )
    with pytest.raises(CiBuildError, match="HTTP 403"):
        builder.dispatch_workflow("previews/scaffolds/x.zip", "x-1")


def test_ci_builder_skips_upload_and_dispatch_on_cache_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ENVIOR_GITHUB_PAT", raising=False)
    (tmp_path / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
    s3, ecr = FakeS3(), FakeEcr(miss_count=0)  # cache hit on first describe_images
    dispatched: list[str] = []
    cfg = CiBuildConfig(ecr_repo_url="123.dkr.ecr.us-west-2.amazonaws.com/envior-previews")
    builder = CiPreviewImageBuilder(
        cfg,
        s3=s3,
        ecr=ecr,
        secretsmanager=FakeSecrets(),
        http_post=lambda url, *_: dispatched.append(url) or 204,
        sleep_fn=lambda _: None,
    )
    image = builder.build_and_push(tmp_path, "cached-app", manifest={"project": {"id": "a"}})
    assert ":sha-" in image
    assert s3.uploads == []
    assert dispatched == []
