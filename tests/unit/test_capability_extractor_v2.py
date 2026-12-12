"""Phase 2 PR L tests: actual reusable capability extraction with boundary evidence."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.capability_extractor_v2 import extract_reusable_capabilities


def test_extracts_real_capabilities_and_rejects_generic_folders(tmp_path: Path) -> None:
    repo = tmp_path / "commerce"
    repo.mkdir()
    (repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    (repo / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    (repo / "main.py").write_text("if __name__ == '__main__': pass\n", encoding="utf-8")

    # Generic folder should NOT qualify as a reusable capability
    (repo / "utils").mkdir()
    (repo / "utils" / "strings.py").write_text("def a(): pass\ndef b(): pass\n", encoding="utf-8")

    # Real domain subsystem with routes, models, config, and tests
    (repo / "billing").mkdir()
    (repo / "billing" / "service.py").write_text(
        "import os\n"
        "from pydantic import BaseModel\n"
        "STRIPE_KEY = os.getenv('STRIPE_API_KEY')\n"
        "class Invoice(BaseModel):\n"
        "    id: str\n"
        "@router.post('/invoices')\n"
        "def create_invoice(): return {}\n",
        encoding="utf-8",
    )
    (repo / "tests").mkdir()
    (repo / "tests" / "test_billing.py").write_text(
        "def test_ok(): assert True\n", encoding="utf-8"
    )

    caps = extract_reusable_capabilities(
        repo, repo_url="https://github.com/org/commerce", commit_sha="a" * 40
    )
    names = {c["name"]: c for c in caps}
    assert "utils" not in names
    assert "billing" in names
    assert names["billing"]["level"] == "subsystem"
    assert "Invoice" in names["billing"]["data_models"]
    assert "STRIPE_API_KEY" in names["billing"]["required_config"]
    assert names["billing"]["license"] == "MIT"
    assert names["billing"]["provenance"]["commit_sha"] == "a" * 40
    assert "commerce-blueprint" in names
    assert names["commerce-blueprint"]["level"] == "blueprint"
