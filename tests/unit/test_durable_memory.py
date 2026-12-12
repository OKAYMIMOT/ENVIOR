"""Phase 4 PR T tests: durable SQLite-backed engineering memory across restarts."""

from __future__ import annotations

from pathlib import Path

import pytest

from workers.intelligence.durable_memory import DurableEngineeringMemory


def test_durable_memory_persists_across_restarts_and_requires_evidence(tmp_path: Path) -> None:
    db_file = tmp_path / "memory.db"
    mem1 = DurableEngineeringMemory(db_file)

    with pytest.raises(ValueError, match="evidence_refs"):
        mem1.record_lesson(
            project_name="ops",
            requirement="billing",
            architecture="fastapi",
            evidence_refs=[],
        )

    lesson = mem1.record_lesson(
        project_name="ops-platform",
        requirement="Integrate sqlite reporter with postgres",
        architecture="fastapi+postgres",
        selected_capabilities=["sqlite-reporter"],
        integration_decisions=["add db-adapter:sqlite-to-postgres"],
        errors_encountered=["OperationalError: sqlite syntax"],
        failed_approaches=["raw regex SQL rewrite"],
        successful_fixes=["parameterized SQLAlchemy dialect adapter"],
        code_changes=["adapters/db_adapter_sqlite_to_postgres.py"],
        test_results={"tests_passed": True},
        security_results={"passed": True},
        environment_requirements={"python": "3.12", "database": "postgres"},
        applicable_conditions=["postgres>=15"],
        known_failure_conditions=["mysql"],
        evidence_refs=["run:abc123", "commit:deadbeef"],
        verified=True,
        confidence=0.92,
    )

    # Simulate process restart with a fresh DurableEngineeringMemory instance
    mem2 = DurableEngineeringMemory(db_file)
    hits = mem2.query_lessons(query="postgres", verified_only=True)
    assert len(hits) == 1
    assert hits[0]["lesson_id"] == lesson.lesson_id
    assert hits[0]["successful_fixes"] == ["parameterized SQLAlchemy dialect adapter"]
    assert "run:abc123" in hits[0]["evidence_refs"]
