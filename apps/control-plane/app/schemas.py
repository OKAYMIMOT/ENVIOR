"""Pydantic schemas for Control Plane API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    slug: str
    name: str
    owner_team: str
    description: str = ""


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    owner_team: str
    description: str
    created_at: datetime


class EnvironmentCreate(BaseModel):
    project_id: str
    name: str
    env_type: str = "sandbox"
    region: str = "us-west-2"


class EnvironmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    env_type: str
    region: str
    state: str
    created_at: datetime


class EnvironmentStateUpdate(BaseModel):
    state: str


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    created_at: datetime


class JobDispatchRequest(BaseModel):
    job_type: str  # "testing" | "simulation" | "reporting"
    target: str = "default"


class JobDispatchResponse(BaseModel):
    environment_id: str
    job_type: str
    status: str


class TemplateCreate(BaseModel):
    slug: str
    name: str
    version: str = "1.0.0"
    description: str = ""


class TemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    version: str
    description: str
    created_at: datetime


class ProjectScaffoldRequest(BaseModel):
    project_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,62}$")
    name: str = Field(min_length=1, max_length=120)
    owner_team: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class ProjectScaffoldTemplateRead(BaseModel):
    slug: str
    name: str
    description: str


class TestRunCreate(BaseModel):
    environment_id: str
    category: str = "integration"
    suite: str = "smoke"
    commit_sha: str = "main@HEAD"


class TestRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    environment_id: str
    category: str
    suite: str
    status: str
    passed_count: int
    failed_count: int
    duration_ms: int
    commit_sha: str
    summary: str
    logs: str
    created_at: datetime


class SimulationCreate(BaseModel):
    environment_id: str
    scenario: str
    fault_type: str = "latency"
    target_url: str | None = None


class SimulationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    environment_id: str
    scenario: str
    fault_type: str
    status: str
    resilience_score: int
    impact_summary: str
    steps_json: str
    created_at: datetime


class SecurityFindingCreate(BaseModel):
    project_id: str
    environment_id: str | None = None
    severity: str = "MEDIUM"
    category: str = "dependency"
    component: str
    title: str
    remediation: str = ""


class SecurityFindingUpdate(BaseModel):
    status: str


class SecurityFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    environment_id: str | None
    severity: str
    category: str
    component: str
    title: str
    remediation: str
    status: str
    created_at: datetime


class ReportCreate(BaseModel):
    project_id: str
    environment_id: str | None = None
    version: str = "v1.0.0"


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    environment_id: str | None
    version: str
    verdict: str
    readiness_score: int
    summary: str
    markdown_body: str
    created_at: datetime


class AssistantRequest(BaseModel):
    project_id: str | None = None
    prompt: str


class AssistantResponse(BaseModel):
    analysis: str
    recommended_actions: list[str]
    risk_level: str
