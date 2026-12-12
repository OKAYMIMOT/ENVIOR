"""Phase 7-8: Software Foundry Composition Planner API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from workers.foundry.assembler import assemble_workspace
from workers.foundry.evolution import plan_project_evolution
from workers.foundry.intake import parse_requirements
from workers.foundry.planner import build_composition_manifest
from workers.testing.integration_harness import run_integration_harness

router = APIRouter(prefix="/api/v1/compositions", tags=["software-foundry"])


class PlanRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=128)
    requirements: str = Field(min_length=3)
    target_stack: dict[str, str]
    candidates: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/plan")
def create_composition_plan(body: PlanRequest) -> dict[str, Any]:
    """Generate a reuse-first, provenance-tracked Composition Manifest."""
    return build_composition_manifest(
        project_name=body.project_name,
        requirements=body.requirements,
        target_stack=body.target_stack,
        candidates=body.candidates,
    )


class AssembleRequest(BaseModel):
    manifest: dict[str, Any]
    output_root: str = Field(min_length=1)
    run_harness: bool = True


@router.post("/assemble")
def assemble_composition_workspace(body: AssembleRequest) -> dict[str, Any]:
    """Assemble an isolated workspace from a Composition Manifest and optionally validate it."""
    from pathlib import Path

    assembled = assemble_workspace(manifest=body.manifest, output_root=Path(body.output_root))
    if body.run_harness:
        try:
            assembled["integration"] = run_integration_harness(Path(assembled["workspace_path"]))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return assembled


class EvolutionRequest(BaseModel):
    repo_path: str = Field(min_length=1)
    project_name: str = Field(min_length=1)


@router.post("/evolution/plan")
def create_evolution_plan(body: EvolutionRequest) -> dict[str, Any]:
    """Generate a safe, evidence-backed evolution plan for an existing project."""
    from pathlib import Path

    try:
        return plan_project_evolution(Path(body.repo_path), project_name=body.project_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class IntakeRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=128)
    prompt: str = Field(min_length=5)


@router.post("/intake")
def intake_requirements(body: IntakeRequest) -> dict[str, Any]:
    """Convert a natural-language application request into a structured Requirements Spec."""
    return parse_requirements(body.project_name, body.prompt)
