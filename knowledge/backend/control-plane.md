---
type: Architecture Component
title: Control Plane & Metadata Schema
description: FastAPI modular monolith managing projects, environments, RBAC, and provisioning jobs without storing project application data.
resource: apps/control-plane/app/main.py
tags: [fastapi, postgresql, alembic, rbac, workers]
status: draft
generated:
  by: antigravity-agent/v1.0
  at: 2026-12-06T23:55:00Z
---

# Control Plane & Metadata Schema

- **API:** `apps/control-plane/app/main.py` (`/health`, `/api/v1/projects`, `/api/v1/environments`).
- **Database:** `apps/control-plane/app/models.py` + Alembic `0001_initial_schema.py` (`organizations`, `projects`, `environments`, `provisioning_jobs`, `audit_events`).
- **Contracts:** `packages/manifest-schema/` (JSON Schema v1.0), `packages/common-models/` (15-state lifecycle & 6-role RBAC), `packages/cloud-adapters/`.
- **Workers:** `workers/provisioning/`, `workers/testing/`, `workers/simulation/`, `workers/reporting/`.
- **Project Builder:** `GET /api/v1/project-builder/templates` lists built-in manifests; `POST /api/v1/project-builder/{template_slug}` returns a customized, validated ZIP starter bundle. Preview deployment remains separate.
