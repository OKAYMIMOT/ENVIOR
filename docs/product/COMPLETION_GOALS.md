# Envior — Remaining Completion Goals (PR #36 → PR #40)

This tracker lists the exact remaining engineering milestones required to take **Envior** from its current verified foundation (PRs #26–#35) to a fully operational **Software Intelligence Foundry & POC Lab** capable of building, testing, scanning, and deploying real products end-to-end.

---

## PR #36 — CI/CD Deployment Unblock & Completion Goals Tracker *(This PR)*
- [x] Fix invalid `aquasecurity/trivy-action@0.28.0` tag in `.github/workflows/cd-ecr.yml` (`@master`)
- [x] Add automatic `aws ecs update-service --force-new-deployment` rollout step to `.github/workflows/cd-ecr.yml`
- [x] Add least-privilege `ecs:UpdateService` IAM policy on `envior-github-actions-ecr` scoped strictly to `envior-prod-control-plane` and `envior-prod-dashboard`
- [x] Format codebase (`ruff format`) so GitHub Actions `CI` passes cleanly

**Acceptance Criteria:**
- `CI` and `CD - Build & Push to ECR` both pass on `main`.
- Live `https://enviorlab.app/health` returns `200 OK` and unauthenticated `POST /api/v1/projects` returns `401 Missing Bearer API token.`.

---

## PR #37 — Real Workspace Assembler & Isolated Integration Harness *(Core Product Engine)*
- [ ] Build `workers/foundry/assembler.py` + `POST /api/v1/compositions/assemble` to materialize a runnable isolated workspace from a Composition Manifest v1.0
- [ ] Copy/wire selected capabilities at pinned commits, generate adapter stubs and missing glue files, and emit a provenance + SBOM manifest
- [ ] Build `workers/testing/integration_harness.py` to run dependency resolution, build, unit/integration tests, and `SecurityGate` inside an isolated workspace
- [ ] Implement bounded repair loop (preserve diffs, logs, and before/after test results) and promote capability maturity `L2 → L3/L4` only on passing evidence
- [ ] Add `envior compose` CLI command + end-to-end unit/integration tests

---

## PR #38 — Live SQS Async Job Worker & Execution Quotas
- [ ] Build `workers/jobs/sqs_worker.py` polling `envior-prod-jobs` SQS queue with DLQ support
- [ ] Dispatch long-running `repo_analyze`, `workspace_assemble`, `integration_test`, and `security_gate` jobs asynchronously
- [ ] Update `JobRecord` (`QUEUED → RUNNING → SUCCEEDED/FAILED/CANCELLED`), stream logs, and attach S3 artifact references
- [ ] Enforce isolated workspace quotas (CPU, memory, disk, timeout, outbound egress deny by default)

---

## PR #39 — Curated Seed Corpus Proof App & Baseline Benchmark *(Handoff §14)*
- [ ] Register and analyze the 4 curated seed repositories (`MovingOn`, `Harborlight`, `Filmbrain`, `Envior`) at pinned commits
- [ ] Extract real Software DNA and candidate capabilities with verified licenses and maturity levels
- [ ] Assemble a small real **distribution/inventory operations application** in an isolated workspace with traceable reuse decisions
- [ ] Run unit, integration, and security scans and produce a complete evidence + provenance report
- [ ] Benchmark the Envior workflow against a conventional AI coding baseline (time, tokens/cost, reuse rate, build/test pass rate)

---

## PR #40 — Local Model Benchmark & Project Evolution Engine *(Handoff §9.5, §13)*
- [ ] Add local inference provider adapter (Ollama / llama.cpp) to `ModelGateway` with no-local-model fallback
- [ ] Benchmark local inference on Ryzen AI 7 / 32 GB RAM vs. remote escalation on real Envior tasks
- [ ] Build `workers/foundry/evolution.py` + `POST /api/v1/evolution/plan` for existing-project dependency audits, duplicate detection, and safe refactor PR generation
