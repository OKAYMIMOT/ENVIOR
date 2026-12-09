---
type: Playbook
title: AWS Landing Zone & Cost Controls
description: Checklist and OpenTofu module layout for AWS Organizations, Control Tower, IAM Identity Center, and AWS Budgets.
resource: infrastructure/aws/
tags: [aws, opentofu, budgets, security]
status: draft
generated:
  by: antigravity-agent/v1.0
  at: 2026-12-06T23:55:00Z
---

# AWS Landing Zone & Cost Controls

- **Pre-written HCL:** `infrastructure/aws/networking/vpc.tf`, `infrastructure/aws/workloads/ecs.tf`, `infrastructure/aws/security/budgets.tf`.
- **Prerequisites:** AWS account ownership/admin access and confirmed monthly budget ceiling.
- **Policy Guardrails:** `policies/iam/`, `policies/network/`, `policies/resource-quotas/`, and `docs/operations/cost-controls.md`.
