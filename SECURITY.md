# Security Policy

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.
Report security issues privately to the platform maintainers with:
- A clear description of the vulnerability and potential impact
- Steps to reproduce or proof-of-concept
- Any suggested remediation

## Baseline Security Controls

- **No secrets in source control:** Enforced via Gitleaks in pre-commit and CI.
- **Static & dependency analysis:** Enforced via Semgrep and Trivy in CI.
- **Least-privilege IAM:** Project workloads never receive organization-management or control-plane administrative credentials.
- **Workload isolation:** Multi-account AWS Organizations boundary + private subnets + default-deny network policies.
