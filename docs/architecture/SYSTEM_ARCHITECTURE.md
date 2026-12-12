# Envior — System Architecture (Code-Verified `v1.0.0`)

**Live Endpoint:** `https://enviorlab.app` (`us-west-2`, AWS Account `528965473467`)

```text
Humans / CI / Antigravity / External Agents
          |
  +-------+-------+
  |               |
envior CLI     MCP Stdio Server (packages/envior_mcp/server.py)
  |               |
  +-------+-------+
          |  HTTPS TLS 1.3 + Authorization: Bearer <token>
          v
AWS ALB (envior-prod-alb, ACM cert, HTTP:80 -> HTTPS:443 301 redirect)
          |
  +-------+-----------------------+
  |                               |
ECS Fargate: control-plane      ECS Fargate: dashboard (optional UI)
(FastAPI /api/v1, 50+ routes)   (Nginx static SPA)
  |
  +---> RDS PostgreSQL 16 (encrypted, Secrets Manager DATABASE_URL)
  +---> AWS Secrets Manager (envior/prod/api-token, database-url, github-preview-pat)
  +---> S3 Artifacts Bucket (envior-artifacts-528965473467, AES256, versioned)
  +---> SQS Queue (envior-prod-jobs + DLQ) ---> ECS Fargate: sqs-worker
```

## Security & Operational Controls
- **Authentication:** `ENVIOR_AUTH_MODE=token` validated via constant-time `hmac.compare_digest` against Secrets Manager `envior/prod/api-token` (plus `jwt`/`oidc` support).
- **Least-Privilege IAM:** Execution role (`ecs_task_execution`) is strictly separated from application task roles (`control_plane_task`, `sqs_worker_task`) and CI/CD OIDC role (`envior-github-actions-ecr`).
- **Deployment Safety:** Trivy `CRITICAL` image scan gate in `.github/workflows/cd-ecr.yml`, ECS `deployment_circuit_breaker` automatic rollback on all 3 services, S3 remote OpenTofu state, and 3 CloudWatch metric alarms (`alb-5xx`, `cp-high-cpu`, `jobs-dlq-nonempty`).
