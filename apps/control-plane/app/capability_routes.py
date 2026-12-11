"""Phase 4: Formal Capability Catalog API routes (contracts, maturity L0-L5, quarantine)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from app.auth import require_permission
from app.db import Base, get_db
from app.models import AuditEvent
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, Integer, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from packages.common_models.rbac import Permission, Role
from workers.intelligence.capability_catalog import (
    VALID_LEVELS,
    VALID_MATURITY,
    compute_scorecard,
)
from workers.intelligence.compatibility import evaluate_compatibility

router = APIRouter(prefix="/api/v1/capabilities", tags=["capabilities"])
DbSession = Annotated[Session, Depends(get_db)]
CreateRole = Annotated[Role, Depends(require_permission(Permission.PROJECT_CREATE))]


def _utcnow() -> datetime:
    return datetime.now(UTC)


class CapabilityRecord(Base):
    __tablename__ = "capabilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    level: Mapped[str] = mapped_column(String(32), nullable=False, default="component")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source_repo: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    source_commit: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    license: Mapped[str] = mapped_column(String(64), nullable=False, default="unknown")
    maturity: Mapped[str] = mapped_column(String(8), nullable=False, default="L0")
    tests_passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    critical_findings: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quarantined: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    quarantine_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    contract_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class CapabilityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    version: str = Field(default="1.0.0", max_length=32)
    level: str = Field(default="component")
    summary: str = Field(default="")
    source_repo: str = Field(default="")
    source_commit: str = Field(default="")
    license: str = Field(default="unknown")
    maturity: str = Field(default="L0")
    tests_passed: bool = False
    critical_findings: int = Field(default=0, ge=0)
    evidence_refs: list[str] = Field(default_factory=list)
    supported_stacks: list[str] = Field(default_factory=list)


class QuarantineRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


def _serialize_cap(cap: CapabilityRecord) -> dict[str, Any]:
    contract = json.loads(cap.contract_json or "{}")
    evidence_refs = contract.get("evidence_refs", [])
    scorecard = compute_scorecard(
        license_name=cap.license,
        maturity=cap.maturity,
        tests_passed=cap.tests_passed,
        critical_findings=cap.critical_findings,
        quarantined=cap.quarantined,
        evidence_count=len(evidence_refs),
    )
    return {
        "id": cap.id,
        "name": cap.name,
        "version": cap.version,
        "level": cap.level,
        "summary": cap.summary,
        "source": {
            "repository": cap.source_repo,
            "commit": cap.source_commit,
            "license": cap.license,
        },
        "maturity": cap.maturity,
        "quarantined": cap.quarantined,
        "quarantine_reason": cap.quarantine_reason,
        "contract": contract,
        "scorecard": scorecard,
        "created_at": cap.created_at.isoformat() if cap.created_at else None,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def register_capability(
    payload: CapabilityCreate, db: DbSession, _role: CreateRole
) -> dict[str, Any]:
    """Register a versioned capability with provenance, maturity, and policy scorecard."""
    if payload.level not in VALID_LEVELS:
        raise HTTPException(status_code=422, detail=f"Invalid level: {payload.level}")
    if payload.maturity not in VALID_MATURITY:
        raise HTTPException(status_code=422, detail=f"Invalid maturity: {payload.maturity}")
    if payload.maturity in {"L3", "L4", "L5"} and not payload.tests_passed:
        raise HTTPException(
            status_code=422,
            detail="Maturity L3+ requires tests_passed=True evidence.",
        )

    contract = {
        "evidence_refs": payload.evidence_refs,
        "supported_stacks": payload.supported_stacks,
    }
    cap = CapabilityRecord(
        name=payload.name,
        version=payload.version,
        level=payload.level,
        summary=payload.summary,
        source_repo=payload.source_repo,
        source_commit=payload.source_commit,
        license=payload.license,
        maturity=payload.maturity,
        tests_passed=payload.tests_passed,
        critical_findings=payload.critical_findings,
        contract_json=json.dumps(contract),
    )
    db.add(cap)
    db.flush()
    db.add(
        AuditEvent(
            actor="system",
            action="capability.registered",
            resource_type="capability",
            resource_id=cap.id,
        )
    )
    db.commit()
    db.refresh(cap)
    return _serialize_cap(cap)


@router.get("")
def search_capabilities(
    db: DbSession,
    q: str = Query(default=""),
    level: str | None = Query(default=None),
    maturity: str | None = Query(default=None),
    exclude_quarantined: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[dict[str, Any]]:
    """Search and filter catalog capabilities."""
    stmt = select(CapabilityRecord).order_by(CapabilityRecord.created_at.desc())
    if level:
        stmt = stmt.where(CapabilityRecord.level == level)
    if maturity:
        stmt = stmt.where(CapabilityRecord.maturity == maturity)
    if exclude_quarantined:
        stmt = stmt.where(CapabilityRecord.quarantined.is_(False))
    rows = list(db.scalars(stmt.limit(limit)))
    if q:
        needle = q.lower()
        rows = [r for r in rows if needle in r.name.lower() or needle in r.summary.lower()]
    return [_serialize_cap(r) for r in rows]


@router.get("/{cap_id}")
def get_capability(cap_id: str, db: DbSession) -> dict[str, Any]:
    """Inspect a capability contract and policy scorecard."""
    cap = db.get(CapabilityRecord, cap_id)
    if cap is None:
        raise HTTPException(status_code=404, detail="Capability not found.")
    return _serialize_cap(cap)


@router.post("/{cap_id}/quarantine")
def quarantine_capability(
    cap_id: str, body: QuarantineRequest, db: DbSession, _role: CreateRole
) -> dict[str, Any]:
    """Quarantine a capability so it is blocked from reuse and composition."""
    cap = db.get(CapabilityRecord, cap_id)
    if cap is None:
        raise HTTPException(status_code=404, detail="Capability not found.")
    cap.quarantined = True
    cap.quarantine_reason = body.reason
    db.add(
        AuditEvent(
            actor="system",
            action="capability.quarantined",
            resource_type="capability",
            resource_id=cap.id,
        )
    )
    db.commit()
    db.refresh(cap)
    return _serialize_cap(cap)


class CompatibilityRequest(BaseModel):
    target_stack: dict[str, str]
    capability: dict[str, Any]


@router.post("/compatibility/evaluate")
def evaluate_capability_compatibility(body: CompatibilityRequest) -> dict[str, Any]:
    """Evaluate compatibility between a target stack and a candidate capability."""
    return evaluate_compatibility(target_stack=body.target_stack, capability=body.capability)
