"""Phase 1 PR H tests: Structural Software DNA graph and evidence links."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.structural_dna import build_structural_dna


def test_build_structural_dna_extracts_graph_and_evidence(tmp_path: Path) -> None:
    repo = tmp_path / "service"
    repo.mkdir()
    (repo / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    (repo / "migrations").mkdir()
    (repo / "migrations" / "001_init.sql").write_text(
        "CREATE TABLE items (id INT);\n", encoding="utf-8"
    )
    (repo / "main.py").write_text(
        "import os\n"
        "from fastapi import FastAPI\n"
        "DB_URL = os.getenv('DATABASE_URL')\n"
        "app = FastAPI()\n"
        "@app.get('/health')\n"
        "def health(): return {'ok': True}\n"
        "if __name__ == '__main__':\n"
        "    pass\n",
        encoding="utf-8",
    )

    dna = build_structural_dna(repo, commit_sha="c" * 40)
    assert dna["commit_sha"] == "c" * 40
    assert any(
        e["source"] == "main.py" and e["target"] == "fastapi" for e in dna["dependency_edges"]
    )
    assert any(
        ep["path"] == "main.py" and ep["confidence"] == "observed" for ep in dna["entrypoints"]
    )
    assert any(
        r["path"] == "/health" and r["evidence"].startswith("main.py:") for r in dna["routes"]
    )
    assert any(c["name"] == "DATABASE_URL" for c in dna["config_requirements"])
    assert "Dockerfile" in dna["build_deployment"]
    assert "migrations/001_init.sql" in dna["migrations"]
    assert dna["coverage"]["full"] >= 1
