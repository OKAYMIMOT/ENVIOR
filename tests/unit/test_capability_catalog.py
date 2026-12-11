"""Phase 4 tests: Capability contracts, maturity L0-L5, hard policy gates, and quarantine."""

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


def test_capability_maturity_hard_gates_and_quarantine() -> None:
    client = _make_client()

    # L3 without tests_passed=True -> 422 rejected
    bad = client.post(
        "/api/v1/capabilities",
        headers=ADMIN,
        json={"name": "unverified-auth", "level": "component", "maturity": "L3"},
    )
    assert bad.status_code == 422

    # Valid L3 MIT capability -> reuse_allowed True
    good = client.post(
        "/api/v1/capabilities",
        headers=ADMIN,
        json={
            "name": "jwt-auth-adapter",
            "level": "component",
            "summary": "Verified JWT Bearer auth adapter",
            "source_repo": "https://github.com/OKAYMIMOT/envior",
            "source_commit": "abc1234",
            "license": "MIT",
            "maturity": "L3",
            "tests_passed": True,
            "evidence_refs": ["pytest:66-passed"],
            "supported_stacks": ["python-fastapi"],
        },
    )
    assert good.status_code == 201
    cap = good.json()
    assert cap["scorecard"]["reuse_allowed"] is True

    # Search finds it
    found = client.get("/api/v1/capabilities?q=jwt&level=component")
    assert found.status_code == 200
    assert len(found.json()) == 1

    # Quarantine blocks reuse and excludes from default search
    q = client.post(
        f"/api/v1/capabilities/{cap['id']}/quarantine",
        headers=ADMIN,
        json={"reason": "Suspicious postinstall script detected"},
    )
    assert q.status_code == 200
    assert q.json()["scorecard"]["reuse_allowed"] is False
    assert client.get("/api/v1/capabilities?q=jwt").json() == []
