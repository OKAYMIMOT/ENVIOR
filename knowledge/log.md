# Universal POC Lab — Session & Architecture Log

## 2026-12-06

* **Repository & CI/CD Foundation:** Initialized `github.com/OKAYMIMOT/envior` (`main` & `develop` branches) with Ruff, Mypy, Pytest, Gitleaks, and Trivy in `.github/workflows/ci.yml`.
* **Architecture & Contracts (PRs #1–#3):** Documented AWS multi-account org, RBAC/isolation model, ADR-0001, threat model, formal Project Manifest JSON Schema v1.0, 15-state `EnvironmentState` machine, and OpenTofu skeletons.
* **Core Software Stack (PRs #4–#18):** Built FastAPI Control Plane + SQLAlchemy models + Alembic migrations, 6-role RBAC matrix, idempotent `ProvisioningRunner` + `CloudAdapter`, testing/simulation/reporting worker stubs, 4 starter project templates, baseline IAM/network/quota policies, React/TypeScript dashboard + Create Project form, Dockerfiles, and pre-written AWS HCL modules (`vpc.tf`, `ecs.tf`, `budgets.tf`).
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).

## 2026-12-08

* **CI, Packaging & Local Dev (PR #19):** Renamed hyphenated packages (`cloud_adapters`, `common_models`, `manifest_schema`), configured `setuptools` discovery + `explicit_package_bases` + runtime/test deps in `pyproject.toml`, and merged `knowledge/` into `main`.
* **Dashboard & IaC Validation:** Added `apps/dashboard/src/vite-env.d.ts` (`tsc && vite build` green) and validated `infrastructure/` formatting with `OpenTofu v1.13.11` (`tofu fmt -check -recursive`).
* **Control Plane, Workers & RBAC:** Added `GET /api/v1/projects/{id}`, `GET /api/v1/environments/{id}`, `PATCH /api/v1/environments/{id}/state`, `GET /api/v1/audit-events`, `workers/testing/runner.py` (`TestingRunner`), `workers/simulation/runner.py` (`SimulationRunner`), `workers/reporting/runner.py` (`ReportingRunner`), `apps/control-plane/app/auth.py` (`require_permission` + HS256 JWT Bearer verification), `apps/control-plane/alembic/` initial migration (`e8a104425786_initial_schema.py`), `packages/cloud_adapters/opentofu.py` (`OpenTofuCloudAdapter`), `CORSMiddleware` + Dashboard Project/Environment creation & state-transition forms, and `scripts/dev.bat`.
* **Next Step:** Connect AWS account + monthly budget ceiling to begin Work Package 1.3 (AWS landing-zone preparation).

## 2026-12-09

* **AWS Production Baseline (`528965473467` / `us-west-2`):** Applied `infrastructure/aws/organizations`, `budgets`, `security` (KMS + CloudTrail), `state-backend` (S3 `envior-tofu-state-528965473467` + DynamoDB `envior-tofu-locks`), and `ecs` (Fargate cluster `envior-prod`, ECR repos, task definitions, ALB `envior-prod-alb-539217214.us-west-2.elb.amazonaws.com`, ECS services, RDS PostgreSQL 16 `envior-prod-pg`, Secrets Manager `envior/prod/database-url`, SQS `envior-prod-jobs` + DLQ, S3 `envior-artifacts-528965473467`, CloudWatch dashboard `envior-prod-overview`, and GitHub OIDC role).
* **Control Plane & Real Execution Engine (`apps/control-plane/app/`):** Added `ENVIOR_AUTH_MODE=oidc` (`iss`/`aud` validation), `ProjectTemplate` registry (`/api/v1/templates`), `lab_routes.py` (`TestRun`, `SimulationRun`, `SecurityFinding`, `ValidationReport`, `POST /environments/{id}/provision-all`, `POST /environments/{id}/lifecycle/{stop,start,reset,destroy}`, `POST /assistant/analyze`, `POST /demo/seed`), and `real_engine.py` executing real `pytest`/`ruff`/`npm test` suites, static secret/security scans, and concurrent HTTP load tests against local repos (`C:\Users\miles\harborlight`, `movingon`, `filmbrain`). Styled `/docs` Swagger UI in dark charcoal/indigo with live `/health` polling.
* **Enterprise Operations Dashboard (`apps/dashboard/src/`):** Built 9-section dark/light UI (`01 Overview` through `09 Settings & Team`) with `lucide-react`, interactive Service Topology & BPMN Chaos Flow (`TopologyView.tsx`), AI Lab Assistant drawer (`AssistantDrawer.tsx`), 1-click advanced test suites & `.md`/`.json`/log downloads (`SecondaryViews.tsx`), per-project dynamic SVG browser tab favicons (`utils/favicon.ts`), 5-second live auto-sync, and standalone Chrome `--app` Desktop shortcuts (`POC Lab Overview.lnk`, `POC Lab Control Plane.lnk`, `Start POC Lab.lnk`).
* **Verification:** `17 passed` in `pytest` (including `test_lab_operations.py`), `ruff check` clean, `tsc && vite build` green, and verified live against real local repos (`MovingOn`: 24/24 passed; `FilmBrain`: 1/1 passed; HTTP load: 30/30 @ 155.8 RPS).
* **Next Step:** Build the **Automated Project Builder** (manifest-driven repo scaffolding + ephemeral Docker/ECS preview URLs) and **Playwright Visual E2E Tester** (with failure screenshots stored in S3 `envior-artifacts-528965473467`).


## 2026-12-10

* **Automated Project Builder:** Added optional `build` block (template, stack, port, health path, preview TTL) to manifest schema v1.0; `workers/provisioning/builder.py` (`scaffold_project`, `PreviewManager` with TTL, dry-run by default); `apps/control-plane/app/builder_routes.py` (`POST/GET/DELETE /api/v1/builds`, 422 on bad manifest, 429 at `ENVIOR_MAX_PREVIEWS`).
* **Visual E2E Tester:** `workers/testing/visual_e2e.py` (Playwright Chromium, failure screenshot, `upload_artifacts` to S3 `envior-artifacts-528965473467`). Optional `e2e` extra in `pyproject.toml`.
* **CI/Housekeeping:** New `builder-preview-e2e` CI job (dry-run); `*.db` gitignored; `tests/unit/test_builder.py` added (26 tests pass total).
* **Not done yet (honest gaps):** real ECS/ALB preview backend (only local Docker + dry-run URL exist), dashboard Preview panel, `ValidationReport` linking of S3 keys, Playwright run against a live preview, removing hard-coded `C:\Users\miles` paths in `real_engine.py`, auth on `/demo/seed`.
* **Next Step:** Implement the ECS/ALB preview backend (target group + listener rule per preview, TTL reaper) and the dashboard Preview panel.

## 2026-12-10 (follow-up)

* **ECS/ALB preview backend:** `workers/provisioning/ecs_preview.py` (`EcsPreviewBackend`: task def, target group, `/preview/<slug>/*` listener rule, Fargate service; teardown on stop). Enabled only with `ENVIOR_BUILDER_BACKEND=ecs` and `ENVIOR_BUILDER_DRY_RUN=false`; config via `ENVIOR_VPC_ID`, `ENVIOR_SUBNETS`, `ENVIOR_TASK_SGS`, `ENVIOR_LISTENER_ARN`, `ENVIOR_EXEC_ROLE_ARN`, `ENVIOR_PREVIEW_ECR_URL`. **Unit-tested with fake boto3 clients only; never run against AWS.** Still needed in IaC: a `envior-previews` ECR repo and IAM permissions for the control-plane task role (ecs/elbv2 create/delete).
* **Dashboard:** section `10 Previews` (`PreviewsView.tsx`) to build/list/destroy previews; `req()` now handles 204. `tsc` + `vite build` green.
* **Evidence linking:** `ValidationReport.artifact_keys` (JSON), `ReportCreate.artifact_keys`, markdown section "6. Visual E2E Evidence", auto-added column at startup (`_ensure_columns`).
* **Housekeeping:** repo paths now `Path.home()`-based with `ENVIOR_REPO_PATHS` override; `POST /demo/seed` requires `ENV_DEPLOY`; `on_event` replaced with lifespan.
* **Next Step:** Add ECR repo + IAM to `infrastructure/aws/ecs`, `tofu plan`, then a supervised first real preview deploy; wire the pipeline's S3 keys into report generation automatically.

## 2026-12-10 (infra applied)

* **Applied to AWS `528965473467`:** `tofu apply` of 6 added / 1 changed / 1 replaced: ECR `envior-previews`, preview SG `sg-0fb54690d8462f24d`, role `envior-prod-control-plane-task` (+ `manage-previews` policy), control-plane task definition re-registered with the task role. Listener ARN output as `preview_listener_arn`.
* **Prefix fix:** ALB forwards `/preview/<slug>/...` unchanged, so scaffolds now answer under that prefix (nginx copies files into `/preview/<slug>/`, FastAPI routes added; node answers all paths).
* **Not yet done:** the running control plane still uses the old image and has no `ENVIOR_BUILDER_BACKEND=ecs` env; no real preview has been deployed. Env values needed: `ENVIOR_VPC_ID=vpc-044ce3780a3e80d83`, `ENVIOR_TASK_SGS=sg-0fb54690d8462f24d`, `ENVIOR_PREVIEW_ECR_URL`, `ENVIOR_LISTENER_ARN`, `ENVIOR_EXEC_ROLE_ARN`, `ENVIOR_SUBNETS` (default VPC subnets).
* **Next Step:** build/push a control-plane image containing the builder, set those env vars in the task definition, then supervised first preview deploy; add Docker to the control-plane image or build previews in CI (control-plane container has no Docker daemon).

## 2026-12-10 (preview pipeline design & next to-do list)

### Decisions
1. **Build location:** GitHub Actions builds and pushes preview images to `envior-previews` via the existing OIDC role; the control plane only deploys already-pushed images (no Docker daemon in the control-plane container).
2. **Scaffold handoff:** Control plane zips and uploads the scaffold to the S3 artifacts bucket, triggers a GitHub `workflow_dispatch` with the S3 key, and polls ECR until the image appears before deploying.
3. **GitHub auth:** Fine-grained GitHub PAT (`Actions: write`, `OKAYMIMOT/envior` only) stored in AWS Secrets Manager, read by the control-plane task role.
4. **Cost guardrails:** Dry-run remains the default; live ECS previews are opt-in per request, capped at 2 concurrent, max 60-minute TTL, with a reaper destroying expired previews.
5. **Access:** Public but unlisted URLs (random slug suffix) over HTTP only for now; add auth/HTTPS before non-demo workloads.
6. **First deploys:** Throwaway static `hello` app first to prove the pipeline end-to-end, then `HarborLight`.

### Gaps to Close
* **Orphaned tasks on restart:** Previews are currently tracked in memory; the reaper must discover previews by their `envior-preview` AWS tag.
* **ALB rule priority collisions:** Current backend hashes the slug for rule priority; replace with collision-safe priority allocation.
* **Secrets Manager IAM:** Control-plane task role needs `secretsmanager:GetSecretValue` for the GitHub PAT secret.
* **HarborLight manifest:** Needs a `build` block verified against supported stacks (`python`, `node`, `static`).
* **User action required:** Mint the fine-grained GitHub PAT and store it in Secrets Manager (agent will not mint credentials).

### Next To-Do List (Order of Work)
1. [x] Create GitHub Actions `workflow_dispatch` workflow (`.github/workflows/build-preview.yml`) to fetch scaffold zip from S3, build Docker image, and push to `envior-previews` ECR via OIDC.
2. [x] Add S3 scaffold upload, GitHub `workflow_dispatch` trigger, and ECR polling (`workers/provisioning/ci_builder.py`) wired into `EcsPreviewBackend`.
3. [x] Implement tag-based preview reaper (`reap_expired`), 2-concurrent cap (`ENVIOR_MAX_PREVIEWS=2`), 60-minute max TTL, opt-in `live` request flag, and collision-safe ALB rule priorities (`_allocate_priority`).
4. [x] Add Secrets Manager secret (`envior/prod/github-preview-pat`), IAM policies (`secretsmanager:GetSecretValue`, `ecs:ListServices`, `ecr:DescribeImages`, and GitHub Actions `s3:GetObject`), and `ENVIOR_*` env vars to `infrastructure/aws/ecs/` (`tofu fmt` + `tofu validate` green; `tofu plan`/`apply` pending AWS credentials).
5. [ ] Store fine-grained GitHub PAT in Secrets Manager, run `tofu plan`/`tofu apply`, build/push updated control-plane image, and run a supervised first live preview deploy with a static `hello` app.
6. [ ] Run the HarborLight preview deploy using `templates/harborlight/manifest.yaml`.

## 2026-12-10 (cross-project dissector & reusable component catalog)

* **Blueprint Dissector (`workers/provisioning/catalog.py`):** Scans local repos (and registers GitHub / NotebookLM references) into reusable `feature`, `foundation`, `skill`, `plugin`, `extension`, `workflow`, and `template` components, ranks recommendations against a query or project manifest, and incorporates selected components into new scaffolds (`reused/<project>/<component>/` + `REUSED_COMPONENTS.md`).
* **Control Plane Catalog API (`apps/control-plane/app/catalog_routes.py`):** Added `GET /api/v1/catalog/components`, `POST /api/v1/catalog/scan`, `POST /api/v1/catalog/register`, and `POST /api/v1/catalog/recommend`, and wired `reuse_components` into `POST /api/v1/builds`.
* **Verification:** `40 passed` in `pytest` (including `test_catalog.py`), `ruff check` + `ruff format --check` + `mypy packages` all green.

## 2026-12-10 (Ultra-Lean FDE Security Lab — PRs #21–#25 merged to `main`)

* **AWS & ECR CD Fixed:** Added GitHub immutable OIDC `sub` claim (`repo:OKAYMIMOT@330191932/envior@1486517959:*`), `apps/control-plane/Dockerfile`, and `apps/dashboard/Dockerfile`; `CD - Build & Push to ECR` green; stored GitHub PAT in `envior/prod/github-preview-pat`; provisioned `aws_security_group.previews_airgapped` (`sg-07b3cd50514f87263`).
* **PR #21 (Scheduled Reaper & Scale-to-Zero):** `scripts/reap_previews.py`, `.github/workflows/reap-previews.yml` (5-min cron), `POST /api/v1/builds/reap`, `POST /api/v1/builds/scale-idle`, and S3 forensic snapshots before reap.
* **PR #22 (Pre-Baked Base Images & ECR Layer Cache):** `infrastructure/docker/base-{python,node}.Dockerfile`, `.github/workflows/build-base-images.yml`, BuildKit ECR layer caching in `build-preview.yml`, SHA-256 content-addressed ECR build cache (`ci_builder.py`), `FARGATE_SPOT`, and `lean_ops.py` (`changed_files`, `compress_ai_context`).
* **PR #23 (FDE Security Lab API Routes):** `apps/control-plane/app/fde_routes.py` exposing `POST /api/v1/security/gate` (`SecurityGate` + SARIF + CycloneDX SBOM + `diff_cves`), `POST /api/v1/reports/bundle` (`SHA256SUMS.txt` zip), `POST /api/v1/shadow-twin/import`, and `POST /api/v1/simulations/purple-team`.
* **PR #24 (Air-Gapped SG & Traffic-Tap Sidecar):** Wired `ENVIOR_AIRGAPPED_SGS` (`outbound_policy: "deny"`) and Envoy HAR `traffic-tap` sidecar (`capture_traffic: true`) into `ecs_preview.py`, `schema_v1.json`, and `infrastructure/aws/ecs/main.tf`.
* **PR #25 (Dashboard FDE & Recipes UI):** Added 1-Click Security & Infra Recipes (`recipes.py`), Air-Gap/Traffic-Tap checkboxes, Reap Expired Now, and per-preview Purple-Team Replay button to `PreviewsView.tsx`.
* **Verification:** `57 passed` in `pytest`, `ruff check`, `mypy packages`, and Dashboard `tsc && vite build` all green on `main` (`3faf16d`).
