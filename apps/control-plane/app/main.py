"""FastAPI Control Plane entrypoint."""

from __future__ import annotations

from typing import Annotated

from app.auth import require_permission
from app.db import Base, engine, get_db
from app.lab_routes import router as lab_router
from app.models import AuditEvent, Environment, Project, ProjectTemplate
from app.schemas import (
    AuditEventRead,
    EnvironmentCreate,
    EnvironmentRead,
    EnvironmentStateUpdate,
    JobDispatchRequest,
    JobDispatchResponse,
    ProjectCreate,
    ProjectRead,
    TemplateCreate,
    TemplateRead,
)
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.common_models import (
    EnvironmentState,
    InvalidStateTransitionError,
    validate_transition,
)
from packages.common_models.rbac import Permission, Role
from workers.reporting.runner import ReportingRunner, ReportJobRequest
from workers.simulation.runner import SimulationJobRequest, SimulationRunner
from workers.testing.runner import TestingRunner, TestJobRequest

DbSession = Annotated[Session, Depends(get_db)]
ProjectCreateRole = Annotated[Role, Depends(require_permission(Permission.PROJECT_CREATE))]
EnvCreateRole = Annotated[Role, Depends(require_permission(Permission.ENV_CREATE))]
EnvDeployRole = Annotated[Role, Depends(require_permission(Permission.ENV_DEPLOY))]

app = FastAPI(
    title="Universal POC Lab Control Plane",
    version="0.1.0",
    description="Central control plane for isolated POC environments.",
)


@app.on_event("startup")
def _init_db() -> None:
    Base.metadata.create_all(bind=engine)


app.include_router(lab_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok"}


@app.post("/api/v1/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: DbSession, _role: ProjectCreateRole) -> Project:
    """Register a new project."""
    existing = db.scalar(select(Project).where(Project.slug == payload.slug))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Project slug already exists.")
    project = Project(**payload.model_dump())
    db.add(project)
    db.flush()
    db.add(
        AuditEvent(
            actor="system",
            action="project.created",
            resource_type="project",
            resource_id=project.id,
        )
    )
    db.commit()
    db.refresh(project)
    return project


@app.get("/api/v1/projects", response_model=list[ProjectRead])
def list_projects(db: DbSession) -> list[Project]:
    """List registered projects."""
    return list(db.scalars(select(Project).order_by(Project.created_at.desc())))


@app.get("/api/v1/projects/{project_id}", response_model=ProjectRead)
def get_project(project_id: str, db: DbSession) -> Project:
    """Fetch a single project by ID."""
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@app.post(
    "/api/v1/environments",
    response_model=EnvironmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_environment(
    payload: EnvironmentCreate, db: DbSession, _role: EnvCreateRole
) -> Environment:
    """Request a new isolated environment."""
    project = db.get(Project, payload.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    env = Environment(**payload.model_dump(), state="REQUESTED")
    db.add(env)
    db.flush()
    db.add(
        AuditEvent(
            actor="system",
            action="environment.requested",
            resource_type="environment",
            resource_id=env.id,
        )
    )
    db.commit()
    db.refresh(env)
    return env


@app.get("/api/v1/environments", response_model=list[EnvironmentRead])
def list_environments(db: DbSession) -> list[Environment]:
    """List environments."""
    return list(db.scalars(select(Environment).order_by(Environment.created_at.desc())))


@app.get("/api/v1/environments/{environment_id}", response_model=EnvironmentRead)
def get_environment(environment_id: str, db: DbSession) -> Environment:
    """Fetch a single environment by ID."""
    env = db.get(Environment, environment_id)
    if env is None:
        raise HTTPException(status_code=404, detail="Environment not found.")
    return env


@app.patch("/api/v1/environments/{environment_id}/state", response_model=EnvironmentRead)
def update_environment_state(
    environment_id: str,
    payload: EnvironmentStateUpdate,
    db: DbSession,
    _role: EnvDeployRole,
) -> Environment:
    """Transition an environment to a new lifecycle state."""
    env = db.get(Environment, environment_id)
    if env is None:
        raise HTTPException(status_code=404, detail="Environment not found.")
    try:
        current = EnvironmentState(env.state)
        target = EnvironmentState(payload.state)
        validate_transition(current, target)
    except (ValueError, InvalidStateTransitionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    env.state = target.value
    db.add(
        AuditEvent(
            actor="system",
            action=f"environment.state.{target.value.lower()}",
            resource_type="environment",
            resource_id=env.id,
        )
    )
    db.commit()
    db.refresh(env)
    return env


@app.get("/api/v1/audit-events", response_model=list[AuditEventRead])
def list_audit_events(db: DbSession) -> list[AuditEvent]:
    """List recent audit events."""
    return list(db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc())))


def _execute_worker_job(environment_id: str, job_type: str, target: str) -> None:
    """Run a worker job in the background."""
    if job_type == "testing":
        TestingRunner().run(TestJobRequest(environment_id=environment_id, suite=target))
    elif job_type == "simulation":
        SimulationRunner().run(SimulationJobRequest(environment_id=environment_id, scenario=target))
    elif job_type == "reporting":
        ReportingRunner().run(ReportJobRequest(environment_id=environment_id))


@app.post(
    "/api/v1/environments/{environment_id}/jobs",
    response_model=JobDispatchResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def dispatch_environment_job(
    environment_id: str,
    payload: JobDispatchRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
    _role: EnvDeployRole,
) -> JobDispatchResponse:
    """Queue a testing, simulation, or reporting worker job for an environment."""
    if payload.job_type not in {"testing", "simulation", "reporting"}:
        raise HTTPException(status_code=400, detail="Invalid job_type.")
    env = db.get(Environment, environment_id)
    if env is None:
        raise HTTPException(status_code=404, detail="Environment not found.")
    background_tasks.add_task(_execute_worker_job, environment_id, payload.job_type, payload.target)
    db.add(
        AuditEvent(
            actor="system",
            action=f"job.queued.{payload.job_type}",
            resource_type="environment",
            resource_id=env.id,
        )
    )
    db.commit()
    return JobDispatchResponse(
        environment_id=environment_id,
        job_type=payload.job_type,
        status="QUEUED",
    )


@app.post("/api/v1/templates", response_model=TemplateRead, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: TemplateCreate, db: DbSession, _role: ProjectCreateRole
) -> ProjectTemplate:
    """Register a new project template."""
    existing = db.scalar(select(ProjectTemplate).where(ProjectTemplate.slug == payload.slug))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Template slug already exists.")
    template = ProjectTemplate(
        slug=payload.slug,
        name=payload.name,
        version=payload.version,
        description=payload.description,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@app.get("/api/v1/templates", response_model=list[TemplateRead])
def list_templates(db: DbSession) -> list[ProjectTemplate]:
    """List all registered project templates."""
    return list(db.scalars(select(ProjectTemplate).order_by(ProjectTemplate.created_at.desc())))
