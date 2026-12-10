"""Automated Project Builder API: scaffold from manifest and manage ephemeral previews."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Annotated, Any

import jsonschema
from app.auth import require_permission
from app.catalog_routes import get_catalog_components
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from packages.common_models.rbac import Permission, Role
from workers.provisioning.builder import BuildError, PreviewInfo, PreviewManager, scaffold_project
from workers.provisioning.catalog import incorporate_components
from workers.testing.policy_gate import evaluate_policies

router = APIRouter(prefix="/api/v1/builds", tags=["project-builder"])

CreateRole = Annotated[Role, Depends(require_permission(Permission.PROJECT_CREATE))]
MAX_ACTIVE_PREVIEWS = int(os.environ.get("ENVIOR_MAX_PREVIEWS", "2"))

_PREVIEWS: dict[str, PreviewInfo] = {}


def _dry_run() -> bool:
    return os.environ.get("ENVIOR_BUILDER_DRY_RUN", "true").lower() != "false"


def _backend(dry_run: bool) -> Any:
    """ECS backend only when explicitly enabled and not in dry-run mode."""
    if not dry_run and os.environ.get("ENVIOR_BUILDER_BACKEND") == "ecs":
        from workers.provisioning.ecs_preview import EcsConfig, EcsPreviewBackend

        return EcsPreviewBackend(EcsConfig.from_env())
    return PreviewManager(dry_run=dry_run)


class BuildRequest(BaseModel):
    manifest: dict[str, Any]
    live: bool = False
    reuse_components: list[str] = Field(default_factory=list)
    enforce_policy: bool = False


class BuildResponse(BaseModel):
    preview_id: str
    url: str
    image_tag: str
    started_at: str
    expires_at: str
    dry_run: bool
    files: list[str]


def _purge_expired() -> None:
    for key in [k for k, v in _PREVIEWS.items() if v.is_expired()]:
        _backend(_PREVIEWS[key].dry_run).stop(_PREVIEWS.pop(key))


def _to_response(p: PreviewInfo, files: list[str]) -> BuildResponse:
    return BuildResponse(
        preview_id=p.preview_id,
        url=p.url,
        image_tag=p.image_tag,
        started_at=p.started_at.isoformat(),
        expires_at=p.expires_at.isoformat(),
        dry_run=p.dry_run,
        files=files,
    )


@router.post("", response_model=BuildResponse, status_code=201)
def create_build(body: BuildRequest, _role: CreateRole) -> BuildResponse:
    _purge_expired()
    if len(_PREVIEWS) >= MAX_ACTIVE_PREVIEWS:
        raise HTTPException(status_code=429, detail="Active preview limit reached.")
    try:
        out_root = Path(tempfile.mkdtemp(prefix="envior-build-"))
        scaffold = scaffold_project(body.manifest, out_root)
        dry_run = _dry_run() and not body.live
        backend = _backend(dry_run)
    except jsonschema.ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.message) from exc
    except BuildError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:  # incomplete ECS config
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if body.enforce_policy:
        policy = evaluate_policies(scaffold.project_dir)
        if not policy.passed:
            msgs = "; ".join(f"{v.rule_id} ({v.control}): {v.message}" for v in policy.violations)
            raise HTTPException(status_code=422, detail=f"Policy gate failed: {msgs}")
    files = list(scaffold.files)
    if body.reuse_components:
        matched = get_catalog_components(body.reuse_components)
        if matched:
            files.extend(incorporate_components(matched, scaffold.project_dir))
    preview = backend.start(body.manifest, scaffold)
    _PREVIEWS[preview.preview_id] = preview
    return _to_response(preview, sorted(set(files)))


@router.get("", response_model=list[BuildResponse])
def list_builds(_role: CreateRole) -> list[BuildResponse]:
    _purge_expired()
    return [_to_response(p, []) for p in _PREVIEWS.values()]


@router.delete("/{preview_id}", status_code=204)
def destroy_build(preview_id: str, _role: CreateRole) -> None:
    preview = _PREVIEWS.pop(preview_id, None)
    if preview is None:
        raise HTTPException(status_code=404, detail="Preview not found.")
    _backend(preview.dry_run).stop(preview)
