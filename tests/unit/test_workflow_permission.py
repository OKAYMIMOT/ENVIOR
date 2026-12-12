"""Phase 1 PR I tests: workflow, contract, and permission boundary analysis."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.workflow_permission import analyze_workflows_and_permissions


def test_workflow_and_permission_analysis_detects_boundaries(tmp_path: Path) -> None:
    repo = tmp_path / "app_repo"
    repo.mkdir()
    (repo / "routes.py").write_text(
        "from fastapi import BackgroundTasks, Depends\n"
        "@router.post('/orders', response_model=OrderRead)\n"
        "def create_order(bg: BackgroundTasks,\n"
        "                 _=Depends(require_permission(Permission.ENV_CREATE))):\n"
        "    authorize_project_access(Role.DEVELOPER, Permission.ENV_CREATE,\n"
        "                             actor_id='u1', project_owner_id='u1')\n"
        "    order.status = 'approved'\n"
        "    return order\n",
        encoding="utf-8",
    )

    res = analyze_workflows_and_permissions(repo, commit_sha="d" * 40)
    assert res["commit_sha"] == "d" * 40
    assert any(
        t["target_state"] == "approved" and t["confidence"] == "observed"
        for t in res["state_transitions"]
    )
    assert any(e["mechanism"] == "BackgroundTasks" for e in res["events_and_jobs"])
    assert any(c["response_model"] == "OrderRead" for c in res["api_contracts"])
    assert any(b["enforcement"] == "require_permission" for b in res["auth_boundaries"])
    assert "Permission.ENV_CREATE" in res["roles_and_permissions"]
    assert "Role.DEVELOPER" in res["roles_and_permissions"]
    assert any(
        o["attribute"] == "project_owner_id" and o["confidence"] == "inferred"
        for o in res["ownership_rules"]
    )
