"""Unit tests for the FastAPI Control Plane."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestingSessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=_engine)


def _override_get_db():
    db = _TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_project_and_environment() -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"slug": "harborlight", "name": "Harborlight", "owner_team": "platform"},
        headers={"X-User-Role": "platform_admin"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    env = client.post(
        "/api/v1/environments",
        json={"project_id": project_id, "name": "harborlight-dev"},
        headers={"X-User-Role": "platform_admin"},
    )
    assert env.status_code == 201
    assert env.json()["state"] == "REQUESTED"
