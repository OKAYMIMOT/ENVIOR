# Universal POC Lab (`ENVIOR`)

A cloud-hosted, team-accessible, enterprise-grade technology validation platform capable of provisioning isolated environments for multiple independent software projects.

## Architecture Overview

- **Cloud Provider (v1.0):** AWS (Multi-account via AWS Organizations & Control Tower, `us-west-2` primary)
- **Control Plane:** FastAPI modular monolith + PostgreSQL + SQS job orchestration
- **Provisioning:** OpenTofu + Ansible + Docker + AWS ECS Fargate
- **Frontend:** React + TypeScript
- **Security:** IAM Identity Center (SSO/MFA), RBAC, KMS, Secrets Manager, CloudTrail/Log Archive, Semgrep, Gitleaks, Trivy

## Repository Structure

```text
├── apps/
│   ├── dashboard/          # React + TypeScript web dashboard
│   └── control-plane/      # FastAPI modular monolith
├── workers/
│   ├── provisioning/       # OpenTofu & Ansible job workers
│   ├── testing/            # Automated test suite runners
│   ├── simulation/         # Mock dependency & scenario runners
│   └── reporting/          # Evidence & report generators
├── packages/
│   ├── project-sdk/        # Shared SDK for project integrations
│   ├── manifest-schema/    # Project manifest JSON Schema & validator
│   ├── common-models/      # Lifecycle state machine & shared models
│   └── cloud-adapters/     # Provider-independent cloud/orchestrator interfaces
├── infrastructure/         # OpenTofu IaC (AWS org, networking, security, workloads)
├── templates/              # Versioned project environment templates
├── services/               # Identity, secrets, monitoring, artifacts
├── tests/                  # Unit, integration, e2e, security, performance
├── policies/               # IAM, network, security, resource quotas
├── docs/                   # Architecture, ADRs, security, operations
└── scripts/                # Developer & operational utilities
```

## Quick Start

```bash
# Install dev dependencies
make install

# Run lint, typecheck, and unit tests
make check
```
