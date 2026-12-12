"""Phase 3 tests: Repository registration, Software DNA analysis, caching, and CLI."""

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


def test_repo_register_analyze_cache_and_inspect(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "sample"\ndependencies = ["fastapi>=0.115.0"]\n',
        encoding="utf-8",
    )
    (tmp_path / "LICENSE").write_text("MIT License\nPermission is hereby granted", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=should-never-be-indexed", encoding="utf-8")
    (tmp_path / "main.py").write_text(
        "class Item(BaseModel):\n    name: str\n\n"
        "@app.get('/items')\ndef list_items():\n    return []\n",
        encoding="utf-8",
    )
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("def test_ok(): assert True\n")

    client = _make_client()

    # 1. Register
    reg = client.post(
        "/api/v1/repositories",
        headers=ADMIN,
        json={
            "name": "sample-repo",
            "local_path": str(tmp_path),
            "source_url": "https://github.com/example/sample",
            "commit_sha": "deadbeef1234",
        },
    )
    assert reg.status_code == 201
    repo_id = reg.json()["id"]

    # 2. First analyze -> uncached, extracts SPDX, deps, AST routes & models
    a1 = client.post(f"/api/v1/repositories/{repo_id}/analyze", headers=ADMIN)
    assert a1.status_code == 200
    body1 = a1.json()
    assert body1["cached"] is False
    assert "Python" in body1["dna"]["technology"]["languages"]
    assert "fastapi>=0.115.0" in body1["dna"]["technology"]["dependencies"]
    assert body1["dna"]["identity"]["license"] == "MIT"
    assert body1["dna"]["interfaces"]["routes"][0]["path"] == "/items"
    assert body1["dna"]["data"]["models"][0]["name"] == "Item"
    assert body1["dna"]["quality"]["test_file_count"] == 1

    # 3. Second analyze at same commit -> cached!
    a2 = client.post(f"/api/v1/repositories/{repo_id}/analyze", headers=ADMIN)
    assert a2.status_code == 200
    assert a2.json()["cached"] is True

    # 4. Retrieve Software DNA via GET
    dna_resp = client.get(f"/api/v1/software-dna/{repo_id}")
    assert dna_resp.status_code == 200
    assert dna_resp.json()["commit_sha"] == "deadbeef1234"


def test_js_ts_dna_extraction(tmp_path: Path) -> None:
    from workers.intelligence.dna_analyzer import analyze_repository

    (tmp_path / "server.ts").write_text(
        "export interface Film { id: string; }\napp.get('/api/films', () => {});\n",
        encoding="utf-8",
    )
    (tmp_path / "app.test.ts").write_text("test('ok', () => {});\n", encoding="utf-8")

    dna = analyze_repository(tmp_path, name="js-sample")
    assert "TypeScript" in dna["technology"]["languages"]
    assert dna["interfaces"]["routes"][0]["path"] == "/api/films"
    assert dna["data"]["models"][0]["name"] == "Film"
    assert dna["quality"]["test_file_count"] == 1
