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

### Phase 1 — API-First & CLI Foundation Hardening *(Completed: PR #27, #35)*
- [x] Publish versioned OpenAPI contract and add API contract tests (`tests/unit/test_api_contract.py`)
- [x] Add pagination, filtering, idempotency keys (`X-Idempotency-Key`), and request size limits on `/api/v1`
- [x] Expand `envior` CLI with `--json`, `--quiet`, `--version`, `--profile`, and predictable exit codes (`0`/`2`/`3`)
- [x] Enable `ENVIOR_AUTH_MODE=token` in production ECS with `ENVIOR_API_TOKEN` in AWS Secrets Manager

### Phase 2 — Job Execution & POC Lab Hardening *(In Progress: PR #28)*
- [x] Persist async job lifecycle (`QUEUED` → `RUNNING` → `SUCCEEDED`/`FAILED`/`CANCELLED`) in SQLAlchemy (`apps/control-plane/app/jobs_routes.py`)
- [x] Add `GET /api/v1/jobs/{id}`, `POST /api/v1/jobs/{id}/cancel`, logs, artifact refs, and `envior jobs list|status|cancel`
- [x] Record reproducibility metadata (`commit_sha`, `image_digest`, timestamps, artifact refs)
- [ ] Enforce isolated workspace execution quotas in SQS worker runtime

### Phase 3 — Repository Ingestion & Software DNA *(Completed: PR #29)*
- [x] `POST /api/v1/repositories` — register repository with immutable commit SHA and source provenance
- [x] Static preflight: license detection, secret exclusion, file limits (`workers/intelligence/dna_analyzer.py`)
- [x] Build evidence-linked Software DNA schema (`Identity`, `Technology`, `Structure`, `Interfaces`, `Quality`, `Deployment`, `Limitations`)
- [x] Persist Software DNA records and support incremental re-analysis (cached by commit SHA + analyzer version)
- [x] Expose `GET /api/v1/software-dna/{repo_id}` and `envior repo add|list|analyze` + `envior dna inspect`

### Phase 4 — Capability Catalog & Maturity Model *(Completed: PR #30)*
- [x] Formal versioned Capability Contract (`component | subsystem | blueprint`) in `apps/control-plane/app/capability_routes.py`
- [x] Evidence-earned maturity levels (`L0` Discovered → `L5` Reused) with L3+ test-evidence gate
- [x] Transparent quality scorecard + hard policy gates (`workers/intelligence/capability_catalog.py`)
- [x] Capability quarantine and CLI/API search (`envior capability search|inspect`)

### Phase 5 — Compatibility & Integration Laboratory *(In Progress: PR #31)*
- [x] Deterministic compatibility evaluator (`workers/intelligence/compatibility.py`)
- [x] Explicit outcomes (`verified`, `adapter_required`, `unverified`, `incompatible`, `blocked`, `insufficient_evidence`)
- [ ] Build isolated integration workspace harness to run contract, API, migration, and security tests

### Phase 6 — Engineering Memory & Learning Loop *(Completed: PR #32)*
- [x] Persist separated memory categories (`apps/control-plane/app/memory_routes.py`)
- [x] Store evidence, confidence, and contradiction flags (`POST /api/v1/engineering-memory/{id}/contradict`)
- [x] Add `envior memory search`

### Phase 7 — Project Planner & Composition Engine *(In Progress: PR #33)*
- [x] Reuse-first selection (`reuse_unchanged`, `adapter`, `fork`, `reject`) in `workers/foundry/planner.py`
- [x] Machine-readable Composition Manifest v1.0 with pinned commits and provenance (`POST /api/v1/compositions/plan`)
- [ ] Assemble isolated workspace, generate adapters/missing code, and run bounded repair loop

### Phase 8 — Validation, Reporting & Catalog Promotion *(In Progress: PR #33)*
- [x] Human approval gate and verification status in Composition Manifest
- [x] Compliance evidence bundle endpoint (`POST /api/v1/reports/bundle`)
- [ ] Gate composed applications on build, unit/integration/E2E tests, and security/SBOM/license scans

### Phase 9 — Agent Integration & Cost-Efficient Model Routing *(In Progress: PR #34)*
- [x] Scoped, allowlisted MCP adapter (`packages/envior_mcp/adapter.py`) delegating strictly to Envior API
- [x] Provider-neutral Model Gateway (`workers/intelligence/model_gateway.py`) with secret redaction, budgets, caching, and no-local-model fallback
- [ ] Benchmark local inference (Ryzen AI 7 / 32 GB RAM) vs remote escalation

### Phase 10 — Seed Corpus Proof & Project Evolution
- [ ] Run end-to-end demonstration on curated seed corpus (`MovingOn`, `Harborlight`, `Filmbrain`, `Envior`)
- [ ] Benchmark Envior workflow vs conventional AI coding baseline
- [ ] Add existing-project evolution workflows (dependency upgrades, safe refactors, regression PRs)
