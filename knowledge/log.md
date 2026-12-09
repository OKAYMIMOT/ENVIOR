# Universal POC Lab — Session & Architecture Log

## 2026-12-06

* **Repository & CI/CD Foundation:** Initialized `github.com/OKAYMIMOT/envior` (`main` & `develop` branches) with Ruff, Mypy, Pytest, Gitleaks, and Trivy in `.github/workflows/ci.yml`.
* **Architecture & Contracts (PRs #1–#3):** Documented AWS multi-account org, RBAC/isolation model, ADR-0001, threat model, formal Project Manifest JSON Schema v1.0, 15-state `EnvironmentState` machine, and OpenTofu skeletons.
* **Core Software Stack (PRs #4–#18):** Built FastAPI Control Plane + SQLAlchemy models + Alembic migrations, 6-role RBAC matrix, idempotent `ProvisioningRunner` + `CloudAdapter`, testing/simulation/reporting worker stubs, 4 starter project templates, baseline IAM/network/quota policies, React/TypeScript dashboard + Create Project form, Dockerfiles, and pre-written AWS HCL modules (`vpc.tf`, `ecs.tf`, `budgets.tf`).
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).

## 2026-12-08

* **CI, Packaging & Local Dev (PR #19):** Renamed hyphenated packages (`cloud_adapters`, `common_models`, `manifest_schema`), configured `setuptools` discovery + `explicit_package_bases` + runtime/test deps in `pyproject.toml`, and merged `knowledge/` into `main`.
* **Dashboard & IaC Validation:** Added `apps/dashboard/src/vite-env.d.ts` (`tsc && vite build` green) and validated `infrastructure/` formatting with `OpenTofu v1.13.11` (`tofu fmt -check -recursive`).
* **Control Plane, Workers & RBAC:** Added `GET /api/v1/projects/{id}`, `GET /api/v1/environments/{id}`, `PATCH /api/v1/environments/{id}/state`, `GET /api/v1/audit-events`, `workers/testing/runner.py` (`TestingRunner`), `workers/simulation/runner.py` (`SimulationRunner`), `workers/reporting/runner.py` (`ReportingRunner`), `apps/control-plane/app/auth.py` (`require_permission` + HS256 JWT Bearer verification), `apps/control-plane/alembic/` initial migration (`e8a104425786_initial_schema.py`), `packages/cloud_adapters/opentofu.py` (`OpenTofuCloudAdapter`), `CORSMiddleware` + Dashboard Project/Environment creation & state-transition forms, and `scripts/dev.bat`; all 15 unit/e2e tests, `ruff`, `mypy`, and `tsc && vite build` pass.
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).
