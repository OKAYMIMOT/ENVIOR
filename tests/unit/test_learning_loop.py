"""Phase 4 PR U tests: verified learning loop, supersession, and negative-attempt isolation."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.durable_memory import DurableEngineeringMemory
from workers.intelligence.learning_loop import ingest_completed_run, retrieve_planning_lessons


def test_learning_loop_recommends_verified_and_excludes_failed_attempts(tmp_path: Path) -> None:
    mem = DurableEngineeringMemory(tmp_path / "loop.db")

    # Failed attempt must NOT be recommended as a successful solution
    ingest_completed_run(
        mem,
        {
            "project_name": "proj-1",
            "requirement": "postgres migration adapter",
            "architecture": "fastapi",
            "attempted_fixes": ["monkeypatch sqlite driver"],
            "errors_encountered": ["SyntaxError in SQL"],
            "tests_passed": False,
            "security_passed": True,
            "environment_requirements": {"database": "postgres"},
            "evidence_refs": ["run:fail-1"],
        },
    )

    # First verified solution
    v1 = ingest_completed_run(
        mem,
        {
            "project_name": "proj-1",
            "requirement": "postgres migration adapter",
            "architecture": "fastapi",
            "attempted_fixes": ["use sqlalchemy dialect adapter v1"],
            "tests_passed": True,
            "security_passed": True,
            "environment_requirements": {"database": "postgres"},
            "evidence_refs": ["run:pass-1"],
        },
    )

    # Newer verified solution supersedes v1
    v2 = ingest_completed_run(
        mem,
        {
            "project_name": "proj-2",
            "requirement": "postgres migration adapter",
            "architecture": "fastapi",
            "attempted_fixes": ["use sqlalchemy dialect adapter v2"],
            "tests_passed": True,
            "security_passed": True,
            "environment_requirements": {"database": "postgres"},
            "evidence_refs": ["run:pass-2"],
        },
        supersede_lesson_id=v1.lesson_id,
    )

    advisory = retrieve_planning_lessons(mem, query="postgres", target_env={"database": "postgres"})
    recs = advisory["recommended_solutions"]
    assert len(recs) == 1
    assert recs[0]["lesson_id"] == v2.lesson_id
    assert recs[0]["successful_fixes"] == ["use sqlalchemy dialect adapter v2"]
    assert len(advisory["known_failed_approaches"]) == 1
    assert advisory["known_failed_approaches"][0]["failed_approaches"] == [
        "monkeypatch sqlite driver"
    ]
