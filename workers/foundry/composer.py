"""Phase 3 PR S: Complete multi-repo application composition with real workflows & sandbox tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from workers.foundry.assembler import validate_project_name
from workers.foundry.real_reuse import assemble_with_real_reuse
from workers.foundry.source_resolver import ResolvedSourceBundle
from workers.testing.integration_harness import run_integration_harness


def compose_application(
    *,
    project_name: str,
    bundles: list[ResolvedSourceBundle],
    output_root: Path,
    app_module_code: str,
    e2e_test_code: str,
    migration_sql: str = (
        "CREATE TABLE IF NOT EXISTS workflow_runs (id INTEGER PRIMARY KEY, payload TEXT);\n"
    ),
    adapters: list[str] | None = None,
    require_multi_repo: bool = True,
    run_in_sandbox: bool = True,
) -> dict[str, Any]:
    """Compose an independently runnable multi-repo application and validate it in the sandbox."""
    safe_name = validate_project_name(project_name)
    manifest = assemble_with_real_reuse(
        project_name=safe_name,
        bundles=bundles,
        output_root=output_root,
        adapters=adapters,
    )
    if require_multi_repo and len(manifest["independent_source_repos"]) < 2:
        raise ValueError(
            "Complete application composition requires real source from at least 2 "
            "independent repositories."
        )

    ws = Path(manifest["workspace_path"])
    (ws / "app").mkdir(exist_ok=True)
    (ws / "app" / "__init__.py").write_text("", encoding="utf-8")
    (ws / "app" / "main.py").write_text(app_module_code, encoding="utf-8")

    (ws / "migrations").mkdir(exist_ok=True)
    (ws / "migrations" / "001_init.sql").write_text(migration_sql, encoding="utf-8")

    (ws / "tests").mkdir(exist_ok=True)
    (ws / "tests" / "test_workflow_e2e.py").write_text(e2e_test_code, encoding="utf-8")

    integration = run_integration_harness(ws) if run_in_sandbox else None

    report = {
        "schema_version": "2.0",
        "project_name": safe_name,
        "workspace_path": str(ws),
        "independent_source_repos": manifest["independent_source_repos"],
        "reused_file_count": len(manifest["reused_files"]),
        "adapted_file_count": len(manifest["adapted_files"]),
        "migration_files": ["migrations/001_init.sql"],
        "integration": integration,
        "tests_passed": bool(integration and integration["tests_passed"]),
    }
    (ws / "composition.report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report
