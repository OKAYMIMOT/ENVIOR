# Envior — Implementation Gap Report & Deployment-Readiness Roadmap

**Baseline Commit:** `bfe8b85` (`main`)
**Live Deployment:** `https://enviorlab.app` (AWS ECS Fargate + ALB HTTPS TLS 1.3 + ACM + RDS PostgreSQL 16 + Secrets Manager + S3 Remote State)
**Authoritative Direction:** [docs/handoffs/CURRENT_AGENT_HANDOFF.md](../handoffs/CURRENT_AGENT_HANDOFF.md)

---

## 1. Current Verified Baseline (What Exists Today)

| Area | Status | Evidence |
| :--- | :--- | :--- |
| **Control Plane API** (`apps/control-plane`) | Implemented & live | FastAPI `/api/v1` (projects, environments, templates, lab ops, FDE routes, catalog, builder); `https://enviorlab.app/health` returns `200 OK` |
| **`envior` CLI** (`packages/envior_cli/cli.py`) | Implemented (v0.1) | Thin API client (`health`, `auth configure`, `projects`, `envs`, `gate`, `bundle`, `shadow-twin`); verified live against `https://enviorlab.app` |
| **Auth & RBAC** (`apps/control-plane/app/auth.py`) | Implemented | 6-role RBAC + `dev`, `token` (Bearer API key), `jwt`, `oidc` modes; unit tested |
| **AWS Infrastructure** (`infrastructure/aws/ecs/`) | Deployed & hardened | ALB HTTPS + HTTP 301 redirect, least-privilege Secrets Manager IAM separation, ECR `scan_on_push`, ECS rollback circuit breakers, S3 remote state |
| **CI/CD & Container Security** (`.github/workflows/cd-ecr.yml`) | Implemented | Hardened Dockerfiles + Trivy `CRITICAL` scan gate before ECR push |
| **POC Lab Workers** (`workers/`) | Partially implemented | `SecurityGate`, `PolicyGate`, `VisualE2ETester`, `EcsPreviewBackend` (collision-safe ALB priorities), `shadow_twin`, `purple_team`, `bundle`, `catalog` |
| **Test Suite** (`tests/unit/`) | Passing | `60 passed` (`pytest`), `ruff check` clean, `0` npm audit vulnerabilities |

---

## 2. Master Build & Deployment-Readiness Checklist (Phases 0–10)

### Phase 0 — Baseline Audit & Agent Memory *(In Progress — This PR)*
- [x] Remove fake 3 demo clients and stale local artifacts
- [x] Harden AWS ALB HTTPS, ACM TLS 1.3, Secrets Manager IAM, Dockerfiles, and S3 remote state
- [x] Pivot to CLI + API-first (`envior` CLI + Bearer API token auth)
- [x] Save master handoff to NotebookLM memory and `docs/handoffs/CURRENT_AGENT_HANDOFF.md`
- [x] Add `AGENTS.md` and `docs/product/ROADMAP.md`

### Phase 1 — API-First & CLI Foundation Hardening
- [x] Publish versioned OpenAPI contract and add API contract tests (`tests/unit/test_api_contract.py`)
- [x] Add pagination, filtering, idempotency keys (`X-Idempotency-Key`), and request size limits on `/api/v1`
- [x] Expand `envior` CLI with `--json`, `--quiet`, `--version`, `--profile`, and predictable exit codes (`0`/`2`/`3`)
- [ ] Enable `ENVIOR_AUTH_MODE=token` in production ECS with `ENVIOR_API_TOKEN` in AWS Secrets Manager

### Phase 2 — Job Execution & POC Lab Hardening
- [x] Persist async job lifecycle (`QUEUED` → `RUNNING` → `SUCCEEDED`/`FAILED`/`CANCELLED`) in SQLAlchemy (`apps/control-plane/app/jobs_routes.py`)
- [x] Add `GET /api/v1/jobs/{id}`, `POST /api/v1/jobs/{id}/cancel`, logs, artifact refs, and `envior jobs list|status|cancel`
- [x] Record reproducibility metadata (`commit_sha`, `image_digest`, timestamps, artifact refs)
- [ ] Enforce isolated workspace execution quotas in SQS worker runtime

### Phase 3 — Repository Ingestion & Software DNA *(First Vertical Slice)*
- [ ] `POST /api/v1/repositories` — register repository with immutable commit SHA and source provenance
- [ ] Static preflight: license detection, secret exclusion, file/size limits, quarantine rules
- [ ] Build evidence-linked Software DNA schema (`Identity`, `Technology`, `Structure`, `Interfaces`, `Data`, `Behavior`, `Quality`, `Deployment`, `Limitations`)
- [ ] Persist Software DNA records and support incremental re-analysis (cache by commit SHA + analyzer version)
- [ ] Expose `GET /api/v1/software-dna/{repo_id}` and `envior repo add|analyze|status` + `envior dna inspect`

### Phase 4 — Capability Catalog & Maturity Model
- [ ] Upgrade `workers/provisioning/catalog.py` to formal versioned Capability Contract (`component | subsystem | blueprint`)
- [ ] Implement evidence-earned maturity levels (`L0` Discovered → `L5` Reused)
- [ ] Add transparent quality scorecard + hard policy gates (license & critical security blockers)
- [ ] Add capability versioning, supersession, quarantine, and CLI/API search (`envior capability search|inspect|verify`)

### Phase 5 — Compatibility & Integration Laboratory
- [ ] Implement compatibility evaluator (runtime, framework, dependencies, DB/schema, auth, license, security)
- [ ] Return structured outcomes (`verified`, `adapter_required`, `unverified`, `incompatible`, `blocked`, `insufficient_evidence`)
- [ ] Build isolated integration workspace harness to run contract, API, migration, and security tests

### Phase 6 — Engineering Memory & Learning Loop
- [ ] Persist separated memory categories (repository, DNA, capability, architecture, execution, failure/repair, project, model eval, governance)
- [ ] Store evidence, confidence, freshness, and contradiction flags (never silently overwrite conflicts)
- [ ] Add `envior memory search` and promotion review workflow

### Phase 7 — Project Planner & Composition Engine
- [ ] Build structured requirements intake model and architecture planner
- [ ] Implement reuse-first selection (`reuse_unchanged`, `configure`, `adapter`, `fork`, `reimplement`, `reject`)
- [ ] Generate machine-readable Composition Manifest with pinned commits and provenance
- [ ] Assemble isolated workspace, generate adapters/missing code, and run bounded repair loop

### Phase 8 — Validation, Reporting & Catalog Promotion
- [ ] Gate composed applications on build, unit/integration/E2E tests, and security/SBOM/license scans
- [ ] Generate complete evidence bundle and provenance report
- [ ] Implement human approval gate for catalog promotion and release

### Phase 9 — Agent Integration & Cost-Efficient Model Routing
- [ ] Expose typed MCP adapter calling authoritative Envior API services (no duplicated logic)
- [ ] Implement provider-neutral Model Gateway with task routing, budgets, caching, and redaction
- [ ] Benchmark local inference (Ryzen AI 7 / 32 GB RAM) vs remote escalation with no-local-model fallback

### Phase 10 — Seed Corpus Proof & Project Evolution
- [ ] Run end-to-end demonstration on curated seed corpus (`MovingOn`, `Harborlight`, `Filmbrain`, `Envior`)
- [ ] Benchmark Envior workflow vs conventional AI coding baseline
- [ ] Add existing-project evolution workflows (dependency upgrades, safe refactors, regression PRs)
