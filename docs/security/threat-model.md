# Security Threat Model & Controls

| Control | Implementation |
| --- | --- |
| User Authentication | IAM Identity Center (SSO + MFA) |
| Authorization | RBAC + explicit per-project membership |
| Cloud Permissions | Least-privilege IAM roles; no org-admin creds in workloads |
| Network Access | Private subnets, default-deny security groups |
| Secrets & Encryption | AWS Secrets Manager, KMS at rest, TLS in transit |
| Audit | Immutable centralized Log Archive account |
| Code & Dependency Security | Semgrep, Gitleaks, Trivy, OWASP ZAP |
| Infrastructure Posture | AWS Config, Security Hub, GuardDuty |
