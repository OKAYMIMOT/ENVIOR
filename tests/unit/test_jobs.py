"""Phase 2 tests: persistent async job lifecycle, cancellation, and CLI commands."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

ADMIN = {"X-User-Role": "platform_admin"}


def _make_client() -> TestClient:
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=eng)
    testing_session = sessionmaker(bind=eng, autoflush=False, autocommit=False)

    def _override() -> Iterator[Session]:
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override
    return TestClient(app)


def test_job_create_inspect_list_and_cancel() -> None:
    client = _make_client()

    created = client.post(
        "/api/v1/jobs",
        headers=ADMIN,
        json={"job_type": "repo_analyze", "target": "envior", "commit_sha": "abc1234"},
    )
    assert created.status_code == 201
    job = created.json()
    assert job["status"] == "QUEUED"
    assert job["commit_sha"] == "abc1234"

    fetched = client.get(f"/api/v1/jobs/{job['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == job["id"]

    listed = client.get("/api/v1/jobs?status=QUEUED&job_type=repo_analyze")
    assert listed.status_code == 200
    assert any(j["id"] == job["id"] for j in listed.json())

    cancelled = client.post(f"/api/v1/jobs/{job['id']}/cancel", headers=ADMIN)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    # Second cancel -> 409 conflict
    again = client.post(f"/api/v1/jobs/{job['id']}/cancel", headers=ADMIN)
    assert again.status_code == 409
