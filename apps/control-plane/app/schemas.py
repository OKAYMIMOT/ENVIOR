"""Pydantic schemas for Control Plane API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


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
