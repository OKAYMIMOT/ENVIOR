# Team RBAC & Environment Isolation Model

## Platform & Project Roles

| Role | Scope | Permissions |
| --- | --- | --- |
| Platform Administrator | Platform | Full platform administration |
| Infrastructure Engineer | Platform | Cloud infrastructure & provisioning |
| Project Administrator | Assigned Project | Manage assigned projects & memberships |
| Developer | Assigned Project | Deploy and test assigned projects |
| Security Reviewer | Platform / Project | View security findings and evidence |
| Read-only Viewer | Assigned Project | View dashboards and reports |

## Isolation Boundaries

- **Control Plane vs. Workloads:** Project workloads never receive organization-management or control-plane administrative IAM credentials.
- **Project-to-Project:** Cross-project network traffic is denied by default (`project_isolation: true`).
- **Membership:** Access to one project (e.g., Harborlight) never grants access to another (e.g., Trading).
