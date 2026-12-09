# Universal POC Lab — Session & Architecture Log

## 2026-12-06

* **Repository & CI/CD Foundation:** Initialized `github.com/OKAYMIMOT/envior` (`main` & `develop` branches) with Ruff, Mypy, Pytest, Gitleaks, and Trivy in `.github/workflows/ci.yml`.
* **Architecture & Contracts (PRs #1–#3):** Documented AWS multi-account org, RBAC/isolation model, ADR-0001, threat model, formal Project Manifest JSON Schema v1.0, 15-state `EnvironmentState` machine, and OpenTofu skeletons.
* **Core Software Stack (PRs #4–#18):** Built FastAPI Control Plane + SQLAlchemy models + Alembic migrations, 6-role RBAC matrix, idempotent `ProvisioningRunner` + `CloudAdapter`, testing/simulation/reporting worker stubs, 4 starter project templates, baseline IAM/network/quota policies, React/TypeScript dashboard + Create Project form, Dockerfiles, and pre-written AWS HCL modules (`vpc.tf`, `ecs.tf`, `budgets.tf`).
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).

## 2026-12-09

* **AWS Landing Zone & Security Baseline (WP 1.3 / 1.4):** Committed and applied `infrastructure/aws/organizations`, `infrastructure/aws/budgets`, and `infrastructure/aws/security` (KMS key + CloudTrail) in AWS account `528965473467`, and initialized/planned `infrastructure/aws/networking`.
* **OpenTofu Workspace Isolation:** Updated `packages/cloud_adapters/opentofu.py` to select/create per-environment OpenTofu workspaces, pass `TF_VAR_environment_id` and `TF_VAR_region`, and parse `tofu output -json`.
* **Async Worker Job Dispatch & Dashboard UI:** Added `POST /api/v1/environments/{id}/jobs` (`BackgroundTasks` + audit events) in `apps/control-plane/app/main.py`, wired **Run Test**, **Simulate**, and **Report** buttons in `apps/dashboard/src/App.tsx`, and added E2E job dispatch assertions in `tests/unit/test_e2e_lifecycle.py` (all 15 `pytest` tests, `ruff`, and `tsc && vite build` pass).
* **Next Step:** Wire live OIDC/IAM Identity Center auth and deploy the Control Plane + Dashboard + Workers to AWS ECS/Fargate.

## 2026-12-08

* **CI, Packaging & Local Dev (PR #19):** Renamed hyphenated packages (`cloud_adapters`, `common_models`, `manifest_schema`), configured `setuptools` discovery + `explicit_package_bases` + runtime/test deps in `pyproject.toml`, and merged `knowledge/` into `main`.
* **Dashboard & IaC Validation:** Added `apps/dashboard/src/vite-env.d.ts` (`tsc && vite build` green) and validated `infrastructure/` formatting with `OpenTofu v1.13.11` (`tofu fmt -check -recursive`).
* **Control Plane, Workers & RBAC:** Added `GET /api/v1/projects/{id}`, `GET /api/v1/environments/{id}`, `PATCH /api/v1/environments/{id}/state`, `GET /api/v1/audit-events`, `workers/testing/runner.py` (`TestingRunner`), `workers/simulation/runner.py` (`SimulationRunner`), `workers/reporting/runner.py` (`ReportingRunner`), `apps/control-plane/app/auth.py` (`require_permission` + HS256 JWT Bearer verification), `apps/control-plane/alembic/` initial migration (`e8a104425786_initial_schema.py`), `packages/cloud_adapters/opentofu.py` (`OpenTofuCloudAdapter`), `CORSMiddleware` + Dashboard Project/Environment creation & state-transition forms, and `scripts/dev.bat`; all 15 unit/e2e tests, `ruff`, `mypy`, and `tsc && vite build` pass.
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).

## 2026-12-09

* **AWS Landing Zone & Security Baseline (WP 1.3 / 1.4):** Committed and applied `infrastructure/aws/organizations`, `infrastructure/aws/budgets`, and `infrastructure/aws/security` (KMS key + CloudTrail) in AWS account `528965473467`, and initialized/planned `infrastructure/aws/networking`.
* **OpenTofu Workspace Isolation:** Updated `packages/cloud_adapters/opentofu.py` to select/create per-environment OpenTofu workspaces, pass `TF_VAR_environment_id` and `TF_VAR_region`, and parse `tofu output -json`.
* **Async Worker Job Dispatch & Dashboard UI:** Added `POST /api/v1/environments/{id}/jobs` (`BackgroundTasks` + audit events) in `apps/control-plane/app/main.py`, wired **Run Test**, **Simulate**, and **Report** buttons in `apps/dashboard/src/App.tsx`, and added E2E job dispatch assertions in `tests/unit/test_e2e_lifecycle.py` (all 15 `pytest` tests, `ruff`, and `tsc && vite build` pass).
* **Next Step:** Wire live OIDC/IAM Identity Center auth and deploy the Control Plane + Dashboard + Workers to AWS ECS/Fargate.
