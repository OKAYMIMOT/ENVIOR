"""Phase 5 PR Z tests: operational readiness — backup/restore verification & workspace cleanup."""

from __future__ import annotations

import os
import time
from pathlib import Path

from workers.intelligence.durable_memory import DurableEngineeringMemory
from workers.provisioning.ops_readiness import (
    backup_sqlite_db,
    cleanup_expired_workspaces,
    restore_and_verify_sqlite_db,
)


def test_backup_restore_verifies_engineering_memory_recovery(tmp_path: Path) -> None:
    db = tmp_path / "memory.db"
    mem = DurableEngineeringMemory(db)
    lesson = mem.record_lesson(
        project_name="ops",
        requirement="recover persistent memory",
        architecture="fastapi",
        successful_fixes=["verified backup"],
        evidence_refs=["run:1"],
        verified=True,
        confidence=0.95,
    )

    backup_file = tmp_path / "backups" / "memory.bak.db"
    meta = backup_sqlite_db(db, backup_file)
    assert backup_file.is_file()

    restored_db = tmp_path / "restored" / "memory.db"
    rest = restore_and_verify_sqlite_db(backup_file, restored_db, expected_sha256=meta["sha256"])
    assert rest["integrity_ok"] is True

    mem_restored = DurableEngineeringMemory(restored_db)
    hits = mem_restored.query_lessons(query="recover", verified_only=True)
    assert len(hits) == 1
    assert hits[0]["lesson_id"] == lesson.lesson_id


def test_workspace_cleanup_removes_expired_and_retains_fresh(tmp_path: Path) -> None:
    root = tmp_path / "workspaces"
    old_ws = root / "old-ws"
    fresh_ws = root / "fresh-ws"
    old_ws.mkdir(parents=True)
    fresh_ws.mkdir(parents=True)

    old_time = time.time() - 7200
    os.utime(old_ws, (old_time, old_time))

    res = cleanup_expired_workspaces(root, max_age_seconds=3600)
    assert res["removed"] == ["old-ws"]
    assert res["retained"] == ["fresh-ws"]
    assert not old_ws.exists()
    assert fresh_ws.exists()
