# AWS Multi-Account Organization Structure

## Organizational Units & Accounts

| Account | OU | Responsibility |
| --- | --- | --- |
| Management | Root | Organization governance and billing (no workloads) |
| Log Archive | Security OU | Centralized, immutable audit logs |
| Security Audit | Security OU | Security Hub, GuardDuty, AWS Config |
| Shared Services | Infrastructure OU | ECR, shared operational tooling |
| Networking | Infrastructure OU | Central network connectivity & egress controls |
| Platform Nonproduction | Workloads OU | Dev/staging of the Universal POC Lab itself |
| Platform Production | Workloads OU | Production control plane |
| Project Sandbox | Workloads OU | Lower-risk temporary projects |
| Dedicated Project Accounts | Workloads OU | On-demand vended accounts for high-isolation workloads |
