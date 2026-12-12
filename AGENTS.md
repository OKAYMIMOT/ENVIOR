# AGENTS.md — Envior Engineering Operating Instructions

## Product Identity
**Envior — AI Software Foundry & POC Infrastructure**
An API-first AI Software Foundry with a continuously expanding Software Intelligence Library and integrated POC Lab:
**understand → evaluate → plan → compose → execute → validate → learn**.

- **Authoritative Product Direction:** [docs/handoffs/CURRENT_AGENT_HANDOFF.md](docs/handoffs/CURRENT_AGENT_HANDOFF.md)
- **Implementation Gap Report & Roadmap:** [docs/product/ROADMAP.md](docs/product/ROADMAP.md)
- **Live Control Plane:** `https://enviorlab.app`

## Core Architecture Rules (Preserve Unless Explicitly Changed)
1. **CLI + API-first:** The FastAPI Control Plane (`/api/v1`) is authoritative. The `envior` CLI (`packages/envior_cli`), optional Dashboard (`apps/dashboard`), and MCP/agent adapters are thin clients—never duplicate business logic across them.
2. **Three Pillars:** Software Intelligence (ingestion, Software DNA, capability catalog, engineering memory), Software Foundry (planning, compatibility, composition, evolution), and POC Lab (isolated execution, builds, tests, security scans, artifacts).
3. **Audit before editing:** The repository is the implementation source of truth; the handoff is the product-direction source of truth. Never claim a feature exists without code and test evidence.
4. **Security boundaries:** Treat external/generated code as untrusted; never expose unrestricted host shell, Docker socket, or cloud admin keys to agents; enforce permissions and quotas in backend code, not prompts alone.
5. **Provenance & maturity:** Capabilities require immutable source commit provenance, license detection, formal contract, and evidence-backed maturity (`L0`–`L5`). Never label code "verified" or "secure" without reproducible test/scan evidence.
6. **Small, reviewable PRs:** Every PR must state problem statement, scope/non-goals, architecture & security impact, exact test results, and known limitations.

## Step-by-Step PR Execution Loop
Follow [docs/product/ROADMAP.md](docs/product/ROADMAP.md) in dependency order (Phase 1 → Phase 10):
1. Pick the next uncompleted checklist item / vertical slice from `docs/product/ROADMAP.md`.
2. Create a dedicated feature branch from `main`, implement the slice with unit/API/CLI tests, and verify `pytest` + `ruff check` pass.
3. Update the checklist in `docs/product/ROADMAP.md` with exact evidence, open a PR against `main`, and merge once checks pass.
4. Automatically continue to the next PR/task in `docs/product/ROADMAP.md` without stopping unless blocked by a required human approval (destructive actions, billable cloud resources, or credentials).


## Model Policy (Mandatory)
- **Planning / Architecture:** `gemini-neon-low` (Gemini Neon Low) ONLY.
- **Task Execution / Coding / Repair:** `gemini-hydrogen-low` (Gemini Hydrogen Low) ONLY.
- **Local Intelligence:** Local Ollama models ONLY.
- **No other remote models are permitted.** Enforced in `workers/intelligence/model_routing.py` (`select_allowed_model`, `validate_remote_model`).
