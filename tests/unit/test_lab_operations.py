"""End-to-end tests for Lab Operations API endpoints."""

from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import yaml

os.environ["ENVIOR_DISABLE_REAL_EXEC"] = "1"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "control-plane"))

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db
client = TestClient(app)
ADMIN = {"X-User-Role": "platform_admin"}


def test_full_lab_operations_and_lifecycle() -> None:
    # 1. Seed clean user projects
    seed = client.post("/api/v1/demo/seed")
    assert seed.status_code == 201
    assert seed.json()["projects"] == 3
    assert seed.json()["environments"] == 3

    projects = client.get("/api/v1/projects").json()
    envs = client.get("/api/v1/environments").json()
    harborlight = next(p for p in projects if p["slug"] == "harborlight")
    hl_env = next(e for e in envs if e["project_id"] == harborlight["id"])
    assert hl_env["state"] == "READY"

    # 2. Lifecycle: stop -> start -> reset -> destroy on a newly created env
    new_env = client.post(
        "/api/v1/environments",
        headers=ADMIN,
        json={"project_id": harborlight["id"], "name": "ephemeral-check"},
    ).json()
    assert (
        client.post(f"/api/v1/environments/{new_env['id']}/provision-all", headers=ADMIN).json()[
            "state"
        ]
        == "READY"
    )
    assert (
        client.post(f"/api/v1/environments/{new_env['id']}/lifecycle/stop", headers=ADMIN).json()[
            "state"
        ]
        == "STOPPED"
    )
    assert (
        client.post(f"/api/v1/environments/{new_env['id']}/lifecycle/start", headers=ADMIN).json()[
            "state"
        ]
        == "READY"
    )
    assert (
        client.post(f"/api/v1/environments/{new_env['id']}/lifecycle/reset", headers=ADMIN).json()[
            "state"
        ]
        == "READY"
    )
    assert (
        client.post(
            f"/api/v1/environments/{new_env['id']}/lifecycle/destroy", headers=ADMIN
        ).json()["state"]
        == "DESTROYED"
    )

    # 3. Test runs, simulations, security findings, reports, and AI assistant
    tr = client.post(
        "/api/v1/test-runs",
        headers=ADMIN,
        json={
            "environment_id": hl_env["id"],
            "category": "security",
            "suite": "auth-mfa-rbac-penetration",
        },
    )
    assert tr.status_code == 201
    assert tr.json()["status"] == "PASSED"

    sim = client.post(
        "/api/v1/simulations",
        headers=ADMIN,
        json={
            "environment_id": hl_env["id"],
            "scenario": "Payment Provider Outage",
            "fault_type": "503-outage",
        },
    )
    assert sim.status_code == 201
    assert sim.json()["status"] == "COMPLETED"

    finding = client.post(
        "/api/v1/security-findings",
        headers=ADMIN,
        json={
            "project_id": harborlight["id"],
            "severity": "HIGH",
            "category": "sast",
            "component": "auth.py",
            "title": "Verify token expiry",
            "remediation": "Enforce exp claim",
        },
    ).json()
    assert (
        client.patch(
            f"/api/v1/security-findings/{finding['id']}",
            headers=ADMIN,
            json={"status": "RESOLVED"},
        ).json()["status"]
        == "RESOLVED"
    )

    rep = client.post(
        "/api/v1/reports",
        headers=ADMIN,
        json={"project_id": harborlight["id"], "version": "v1.0.0"},
    )
    assert rep.status_code == 201
    assert rep.json()["verdict"] == "APPROVED"

    ai = client.post(
        "/api/v1/assistant/analyze",
        json={"project_id": harborlight["id"], "prompt": "Check release readiness"},
    )
    assert ai.status_code == 200
    assert ai.json()["risk_level"] == "LOW"

    # 4. Dark-themed Swagger UI docs
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "POC LAB" in docs.text


def test_project_builder_downloads_customized_valid_manifest() -> None:
    templates = client.get("/api/v1/project-builder/templates")
    assert templates.status_code == 200
    assert {item["slug"] for item in templates.json()} == {
        "ai-application",
        "api-service",
        "trading",
        "web-application",
    }

    response = client.post(
        "/api/v1/project-builder/web-application",
        headers=ADMIN,
        json={
            "project_id": "sample-web",
            "name": "Sample Web",
            "owner_team": "platform",
            "description": "A generated starter",
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"

    with ZipFile(BytesIO(response.content)) as bundle:
        manifest = yaml.safe_load(bundle.read("sample-web/manifest.yaml"))
        assert manifest["project"] == {
            "id": "sample-web",
            "name": "Sample Web",
            "description": "A generated starter",
            "owner_team": "platform",
        }
        assert "sample-web/services/service-1/README.md" in bundle.namelist()


def test_project_builder_rejects_unknown_template_and_unsafe_project_id() -> None:
    payload = {
        "project_id": "sample-web",
        "name": "Sample Web",
        "owner_team": "platform",
    }
    denied = client.post(
        "/api/v1/project-builder/web-application",
        headers={"X-User-Role": "developer"},
        json=payload,
    )
    assert denied.status_code == 403

    unknown = client.post(
        "/api/v1/project-builder/not-a-template",
        headers=ADMIN,
        json=payload,
    )
    assert unknown.status_code == 404

    unsafe = client.post(
        "/api/v1/project-builder/web-application",
        headers=ADMIN,
        json={**payload, "project_id": "../outside"},
    )
    assert unsafe.status_code == 422
