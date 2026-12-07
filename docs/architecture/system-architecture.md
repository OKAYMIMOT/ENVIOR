# System Architecture Specification (v1.0)

## Four Principal Layers

1. **Management and Control Plane** (`apps/control-plane/`, `apps/dashboard/`)
   - FastAPI modular monolith + PostgreSQL (metadata only) + SQS job queue.
   - Manages projects, memberships, templates, environment lifecycles, and audit events.
   - **Boundary:** Never stores project application data and never acts as a shared runtime server.
2. **Infrastructure Provisioning** (`workers/provisioning/`, `infrastructure/`)
   - OpenTofu + Ansible + Docker + AWS ECS Fargate.
   - Idempotent, retryable, auditable provisioning jobs triggered via SQS.
3. **Isolated Project Execution**
   - Dedicated VPCs / private subnets / ECS clusters, or dedicated AWS accounts for high-isolation workloads.
4. **Shared Monitoring and Operational Services** (`services/`)
   - CloudWatch + Grafana, immutable Log Archive, Secrets Manager, KMS, Security Hub, GuardDuty, S3 artifacts.
