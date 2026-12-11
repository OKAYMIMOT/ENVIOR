"""Phase 7-8: Software Foundry Composition Planner API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from workers.foundry.planner import build_composition_manifest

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
