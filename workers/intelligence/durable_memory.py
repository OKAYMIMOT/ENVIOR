"""Phase 4 PR T: Durable SQLite-backed Engineering Memory (separate from capability catalog)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class EngineeringLesson:
    """Durable record of engineering experience from building/integrating software."""

    lesson_id: str
    project_name: str
    requirement: str
    architecture: str
    selected_capabilities: tuple[str, ...] = field(default_factory=tuple)
    integration_decisions: tuple[str, ...] = field(default_factory=tuple)
    errors_encountered: tuple[str, ...] = field(default_factory=tuple)
    failed_approaches: tuple[str, ...] = field(default_factory=tuple)
    successful_fixes: tuple[str, ...] = field(default_factory=tuple)
    code_changes: tuple[str, ...] = field(default_factory=tuple)
    test_results: dict[str, Any] = field(default_factory=dict)
    security_results: dict[str, Any] = field(default_factory=dict)
    environment_requirements: dict[str, Any] = field(default_factory=dict)
    applicable_conditions: tuple[str, ...] = field(default_factory=tuple)
    known_failure_conditions: tuple[str, ...] = field(default_factory=tuple)
    evidence_refs: tuple[str, ...] = field(default_factory=tuple)
    verified: bool = False
    confidence: float = 0.5
    superseded_by: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DurableEngineeringMemory:
    """SQLite-persisted store for engineering lessons, separate from the capability catalog."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS engineering_lessons (
                    lesson_id TEXT PRIMARY KEY,
                    project_name TEXT NOT NULL,
                    requirement TEXT NOT NULL,
                    verified INTEGER NOT NULL,
                    confidence REAL NOT NULL,
                    superseded_by TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def record_lesson(
        self,
        *,
        project_name: str,
        requirement: str,
        architecture: str,
        selected_capabilities: list[str] | None = None,
        integration_decisions: list[str] | None = None,
        errors_encountered: list[str] | None = None,
        failed_approaches: list[str] | None = None,
        successful_fixes: list[str] | None = None,
        code_changes: list[str] | None = None,
        test_results: dict[str, Any] | None = None,
        security_results: dict[str, Any] | None = None,
        environment_requirements: dict[str, Any] | None = None,
        applicable_conditions: list[str] | None = None,
        known_failure_conditions: list[str] | None = None,
        evidence_refs: list[str] | None = None,
        verified: bool = False,
        confidence: float = 0.5,
    ) -> EngineeringLesson:
        if not evidence_refs:
            raise ValueError("Every engineering lesson must reference supporting evidence_refs.")

        lesson = EngineeringLesson(
            lesson_id=f"mem_{uuid.uuid4().hex[:16]}",
            project_name=project_name,
            requirement=requirement,
            architecture=architecture,
            selected_capabilities=tuple(selected_capabilities or ()),
            integration_decisions=tuple(integration_decisions or ()),
            errors_encountered=tuple(errors_encountered or ()),
            failed_approaches=tuple(failed_approaches or ()),
            successful_fixes=tuple(successful_fixes or ()),
            code_changes=tuple(code_changes or ()),
            test_results=dict(test_results or {}),
            security_results=dict(security_results or {}),
            environment_requirements=dict(environment_requirements or {}),
            applicable_conditions=tuple(applicable_conditions or ()),
            known_failure_conditions=tuple(known_failure_conditions or ()),
            evidence_refs=tuple(evidence_refs),
            verified=verified,
            confidence=max(0.0, min(1.0, float(confidence))),
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO engineering_lessons
                (lesson_id, project_name, requirement, verified, confidence,
                 superseded_by, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson.lesson_id,
                    lesson.project_name,
                    lesson.requirement,
                    1 if lesson.verified else 0,
                    lesson.confidence,
                    lesson.superseded_by,
                    json.dumps(lesson.to_dict()),
                    lesson.created_at,
                ),
            )
        return lesson

    def supersede_lesson(self, old_lesson_id: str, new_lesson_id: str) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM engineering_lessons WHERE lesson_id = ?",
                (old_lesson_id,),
            ).fetchone()
            if not row:
                raise ValueError(f"Lesson not found: {old_lesson_id}")
            payload = json.loads(row[0])
            payload["superseded_by"] = new_lesson_id
            conn.execute(
                """
                UPDATE engineering_lessons
                SET superseded_by = ?, payload_json = ?
                WHERE lesson_id = ?
                """,
                (new_lesson_id, json.dumps(payload), old_lesson_id),
            )

    def query_lessons(
        self,
        *,
        query: str = "",
        verified_only: bool = True,
        include_superseded: bool = False,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        if verified_only:
            clauses.append("verified = 1")
        if not include_superseded:
            clauses.append("superseded_by IS NULL")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT payload_json FROM engineering_lessons {where} ORDER BY confidence DESC"
            ).fetchall()

        q = query.lower().strip()
        results: list[dict[str, Any]] = []
        for (raw,) in rows:
            item = json.loads(raw)
            if q and q not in raw.lower():
                continue
            results.append(item)
        return results
