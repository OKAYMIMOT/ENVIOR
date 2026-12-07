# ADR-0001: AWS Multi-Account Foundation & ECS Fargate

- **Status:** Accepted
- **Date:** 2026-12-06

## Context

We need enterprise-grade workload isolation, auditability, and scalability without the operational overhead of managing a Kubernetes control plane in v1.0.

## Decision

1. Use **AWS Organizations + AWS Control Tower** for account-level workload isolation and centralized security/logging.
2. Use **Amazon ECS Fargate** as the initial container orchestrator, behind a provider-independent `cloud-adapters` interface so Kubernetes or other clouds can be introduced later.
3. Use **FastAPI** as a modular monolith with **PostgreSQL** (metadata only) and **SQS** workers.
4. Use **OpenTofu** with **GitHub Actions OIDC** (no long-lived AWS keys).
