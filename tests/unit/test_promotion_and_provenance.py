"""Tests for Capability Promotion, Supersession, CycloneDX SBOM, and PROVENANCE.md."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from workers.foundry.assembler import assemble_workspace
from workers.foundry.planner import build_composition_manifest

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


def test_capability_promote_and_supersede() -> None:
    client = _make_client()
    cap = client.post(
        "/api/v1/capabilities",
        headers=ADMIN,
        json={"name": "auth-v1", "level": "component", "maturity": "L2", "license": "MIT"},
    ).json()

    # L3 without evidence -> 422
    bad = client.post(
        f"/api/v1/capabilities/{cap['id']}/promote",
        headers=ADMIN,
        json={"target_maturity": "L3", "tests_passed": True, "evidence_refs": []},
    )
    assert bad.status_code == 422

    # L3 with evidence -> 200
    ok = client.post(
        f"/api/v1/capabilities/{cap['id']}/promote",
        headers=ADMIN,
        json={"target_maturity": "L3", "tests_passed": True, "evidence_refs": ["pytest:89-pass"]},
    )
    assert ok.status_code == 200
    assert ok.json()["maturity"] == "L3"

    # Supersede preserves history and quarantines old version
    sup = client.post(
        f"/api/v1/capabilities/{cap['id']}/supersede",
        headers=ADMIN,
        json={"replacement_id": "auth-v2", "reason": "Upgraded to OIDC"},
    )
    assert sup.status_code == 200
    assert sup.json()["quarantined"] is True
    assert sup.json()["contract"]["superseded_by"] == "auth-v2"


def test_assembler_emits_cyclonedx_sbom_and_provenance(tmp_path: Path) -> None:
    manifest = build_composition_manifest(
        project_name="sbom-demo",
        requirements="Build an inventory API",
        target_stack={"language": "python"},
        candidates=[
            {
                "name": "envior-core",
                "languages": ["python"],
                "license": "MIT",
                "maturity": "L3",
                "source_commit": "abc999",
            }
        ],
    )
    out = assemble_workspace(manifest=manifest, output_root=tmp_path)
    sbom = json.loads(Path(out["sbom_path"]).read_text(encoding="utf-8"))
    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["components"][0]["name"] == "envior-core"
    prov = Path(out["provenance_path"]).read_text(encoding="utf-8")
    assert "envior-core" in prov
    assert "abc999" in prov
