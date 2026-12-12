"""Phase 7-8: Software Foundry Composition Planner API routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.auth import require_permission
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from packages.common_models.rbac import Permission, Role
from workers.foundry.assembler import (
    assemble_workspace,
    get_approved_workspace_roots,
    resolve_approved_path,
    validate_project_name,
)
from workers.foundry.evolution import plan_project_evolution
from workers.foundry.intake import parse_requirements
from workers.foundry.planner import build_composition_manifest

router = APIRouter(prefix="/api/v1/compositions", tags=["software-foundry"])
_REQUIRE_COMPOSITION_AUTH = Depends(require_permission(Permission.ENV_CREATE, require_auth=True))


class PlanRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=128)
    requirements: str = Field(min_length=3)
    target_stack: dict[str, str]
    candidates: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/plan")
def create_composition_plan(
    body: PlanRequest,
    _role: Role = _REQUIRE_COMPOSITION_AUTH,
) -> dict[str, Any]:
    """Generate a reuse-first, provenance-tracked Composition Manifest."""
    try:
        safe_name = validate_project_name(body.project_name)
        return build_composition_manifest(
            project_name=safe_name,
            requirements=body.requirements,
            target_stack=body.target_stack,
            candidates=body.candidates,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


class AssembleRequest(BaseModel):
    manifest: dict[str, Any]
    output_root: str = Field(min_length=1)
    run_harness: bool = False


@router.post("/assemble")
def assemble_composition_workspace(
    body: AssembleRequest,
    _role: Role = _REQUIRE_COMPOSITION_AUTH,
) -> dict[str, Any]:
    """Assemble an isolated workspace from a Composition Manifest within approved directories."""
    if body.run_harness:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Executing generated code inside the control plane is disabled. "
                "Run integration validation in an isolated worker environment."
            ),
        )
    try:
        return assemble_workspace(
            manifest=body.manifest,
            output_root=Path(body.output_root),
            approved_roots=get_approved_workspace_roots(),
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


class EvolutionRequest(BaseModel):
    repo_path: str = Field(min_length=1)
    project_name: str = Field(min_length=1)


@router.post("/evolution/plan")
def create_evolution_plan(
    body: EvolutionRequest,
    _role: Role = _REQUIRE_COMPOSITION_AUTH,
) -> dict[str, Any]:
    """Generate a safe, evidence-backed evolution plan for an existing project."""
    try:
        safe_name = validate_project_name(body.project_name)
        safe_repo_path = resolve_approved_path(Path(body.repo_path))
        return plan_project_evolution(safe_repo_path, project_name=safe_name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


class IntakeRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=128)
    prompt: str = Field(min_length=5)


@router.post("/intake")
def intake_requirements(
    body: IntakeRequest,
    _role: Role = _REQUIRE_COMPOSITION_AUTH,
) -> dict[str, Any]:
    """Convert a natural-language application request into a structured Requirements Spec."""
    try:
        safe_name = validate_project_name(body.project_name)
        return parse_requirements(safe_name, body.prompt)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
