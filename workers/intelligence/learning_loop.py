"""Phase 4 PR U: Verified learning loop — analyze completed runs and advise future planning."""

from __future__ import annotations

from typing import Any

from workers.intelligence.durable_memory import DurableEngineeringMemory, EngineeringLesson


def ingest_completed_run(
    memory: DurableEngineeringMemory,
    run_record: dict[str, Any],
    *,
    supersede_lesson_id: str | None = None,
) -> EngineeringLesson:
    """Analyze a completed build/integration run and persist a verified or failed lesson.

    Failed runs are recorded with `verified=False` and `failed_approaches` so they are
    never recommended as successful solutions. This function never modifies production code.
    """
    tests_passed = bool(run_record.get("tests_passed", False))
    security_passed = bool(run_record.get("security_passed", False))
    verified = tests_passed and security_passed

    attempted_fixes = list(run_record.get("attempted_fixes", []))
    successful_fixes = attempted_fixes if verified else []
    failed_approaches = [] if verified else attempted_fixes

    confidence = 0.9 if verified else 0.2
    lesson = memory.record_lesson(
        project_name=str(run_record.get("project_name", "unknown")),
        requirement=str(run_record.get("requirement", "")),
        architecture=str(run_record.get("architecture", "unknown")),
        selected_capabilities=list(run_record.get("selected_capabilities", [])),
        integration_decisions=list(run_record.get("integration_decisions", [])),
        errors_encountered=list(run_record.get("errors_encountered", [])),
        failed_approaches=failed_approaches,
        successful_fixes=successful_fixes,
        code_changes=list(run_record.get("code_changes", [])),
        test_results={"tests_passed": tests_passed},
        security_results={"security_passed": security_passed},
        environment_requirements=dict(run_record.get("environment_requirements", {})),
        applicable_conditions=list(run_record.get("applicable_conditions", [])),
        known_failure_conditions=list(run_record.get("known_failure_conditions", [])),
        evidence_refs=list(run_record.get("evidence_refs", [])),
        verified=verified,
        confidence=confidence,
    )

    if supersede_lesson_id and verified:
        memory.supersede_lesson(supersede_lesson_id, lesson.lesson_id)

    return lesson


def retrieve_planning_lessons(
    memory: DurableEngineeringMemory,
    *,
    query: str,
    target_env: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Retrieve verified solutions and known failure warnings for future planning."""
    verified_hits = memory.query_lessons(query=query, verified_only=True, include_superseded=False)
    all_hits = memory.query_lessons(query=query, verified_only=False, include_superseded=False)

    env_filter = target_env or {}
    recommended: list[dict[str, Any]] = []
    for item in verified_hits:
        item_env = item.get("environment_requirements", {})
        if env_filter and any(
            k in item_env and str(item_env[k]).lower() != str(v).lower()
            for k, v in env_filter.items()
        ):
            continue
        recommended.append(item)

    warnings = [
        {
            "lesson_id": item["lesson_id"],
            "failed_approaches": item["failed_approaches"],
            "errors_encountered": item["errors_encountered"],
            "evidence_refs": item["evidence_refs"],
        }
        for item in all_hits
        if not item.get("verified") and item.get("failed_approaches")
    ]

    return {
        "query": query,
        "recommended_solutions": recommended,
        "known_failed_approaches": warnings,
    }
