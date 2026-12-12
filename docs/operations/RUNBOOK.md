# Envior Production Operator Runbook

**Production URL:** `https://enviorlab.app`  
**AWS Account:** `528965473467` (`us-west-2`)  
**ECS Cluster:** `envior-prod` (`envior-prod-control-plane`, `envior-prod-dashboard`, `envior-prod-sqs-worker`)

---

## 1. Standard Deployment
Merging any PR into `main` triggers:
1. **CI** (`ruff format --check`, `ruff check`, `mypy packages`, `pytest`)
2. **CD - Build & Push to ECR** (Docker build → Trivy `CRITICAL` scan gate → ECR push → `aws ecs update-service --force-new-deployment`)

## 2. Automated & Manual Rollback
- **Automatic:** All 3 ECS services have `deployment_circuit_breaker { enable = true; rollback = true }`. If new tasks fail health checks, ECS automatically rolls back to the last healthy task definition revision.
- **Manual rollback to previous revision:**
  ```powershell
  aws ecs update-service --cluster envior-prod --service envior-prod-control-plane --task-definition envior-prod-control-plane:<PREV_REV> --region us-west-2
  ```

## 3. Secret Rotation
- **API Token (`envior/prod/api-token`):**
  1. Update secret value in AWS Secrets Manager (`aws secretsmanager put-secret-value --secret-id envior/prod/api-token --secret-string <NEW_TOKEN> --region us-west-2`).
  2. Force a new ECS deployment (`aws ecs update-service --cluster envior-prod --service envior-prod-control-plane --force-new-deployment --region us-west-2`).
  3. Update local CLI: `python -m packages.envior_cli.cli auth configure --url https://enviorlab.app --token <NEW_TOKEN>`.
- **Database URL (`envior/prod/database-url`):** Managed by OpenTofu in `infrastructure/aws/ecs/main.tf` (remote state: `s3://envior-tofu-state-528965473467/ecs/terraform.tfstate`).

## 4. CloudWatch Alarms & SQS DLQ Recovery
- Alarms monitored: `envior-prod-alb-5xx`, `envior-prod-cp-high-cpu`, `envior-prod-jobs-dlq-nonempty`.
- Logs: CloudWatch Log Group `/ecs/envior-prod/control-plane` (streams: `control-plane/*`, `dashboard/*`, `sqs-worker/*`).
- To inspect failed SQS jobs, poll `envior-prod-jobs-dlq` in AWS Console or CLI and redrive once the root cause is fixed.
