"""Phase 6 tests: Engineering Memory persistence, evidence gate, search, and contradictions."""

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


def test_engineering_memory_lifecycle() -> None:
    client = _make_client()

    # Reviewed without evidence -> 422
    bad = client.post(
        "/api/v1/engineering-memory",
        headers=ADMIN,
        json={
            "category": "failure_repair",
            "title": "Unverified fix",
            "summary": "Claimed fix without logs",
            "reviewed": True,
        },
    )
    assert bad.status_code == 422

    # Valid evidence-backed record
    ok = client.post(
        "/api/v1/engineering-memory",
        headers=ADMIN,
        json={
            "category": "failure_repair",
            "title": "ALB SG description forces replacement",
            "summary": "Keep SG description unchanged to add port 443 in-place.",
            "evidence_refs": ["tofu:apply-2026-12-11"],
            "confidence": 0.95,
            "reviewed": True,
        },
    )
    assert ok.status_code == 201
    rec_id = ok.json()["id"]

    # Search finds it
    found = client.get("/api/v1/engineering-memory?q=ALB&category=failure_repair")
    assert found.status_code == 200
    assert len(found.json()) == 1

    # Contradict preserves record
    c = client.post(f"/api/v1/engineering-memory/{rec_id}/contradict", headers=ADMIN)
    assert c.status_code == 200
    assert c.json()["status"] == "CONTRADICTED"
