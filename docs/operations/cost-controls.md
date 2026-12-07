# Cost Management & Operational Guardrails (WP 1.5)

## Spending Categories

| Category | Examples |
| --- | --- |
| Permanent Infrastructure | Control plane, PostgreSQL, monitoring, S3/ECR |
| On-Demand Infrastructure | Project environments, test runners, temporary DBs |
| Testing & External Services | AI APIs, traffic generation, security scanning |

## Enforced Safeguards

- **AWS Budgets:** Notifications at 50%, 80%, and 100% of the monthly ceiling.
- **Per-Project Quotas:** Enforced via manifest `resources` (`cpu_limit`, `memory_limit`, `storage_limit_gb`).
- **Auto-Stop & Expiration:** Idle sandbox environments automatically stop (`auto_stop: true`) and expire after `retention_days`.
- **No Unrestricted Autoscaling:** Explicit upper bounds on all ECS/Fargate tasks.
- **Failed Provisioning Cleanup:** Provisioning workers must tear down partial resources on `FAILED` transitions.
- **Mandatory Tagging:** `Project`, `Environment`, `OwnerTeam`, `ManagedBy`, `Platform`.
