# Envior — Evidence-Backed Status & Completion Audit

**Status:** **PHASE 0 HARDENING COMPLETE (IN PROGRESS TOWARD FULL FOUNDRY GA)**  
**Live Control Plane:** `https://enviorlab.app`  
**Repository:** `https://github.com/OKAYMIMOT/envior`

## Verified Capabilities (Measured Evidence)
- [x] **Composition Security & Authorization (Phase 0 PR A–C):** Strict input validation, `json.dumps` safe code serialization, approved-workspace path/symlink guards, control-plane execution blocking, RBAC enforcement on Foundry/API/MCP routes, anti-role-header escalation, and configurable rate/payload limits.
- [x] **Fail-Closed Sandbox & Security Gates (Phase 0 PR B & D):** Disposable isolated execution workspaces with secret stripping, default outbound network blocking, timeout/cancellation cleanup, fail-closed container isolation mode, and mandatory-scanner tracking in `SecurityGate` (`executed` / `missing` / `failed` / `skipped`).
- [x] **Seed Corpus Proof (Phase 0 PR E):** `scripts/run_seed_proof.py` resolves actual immutable Git commit SHAs (or deterministic content hashes), copies real source roots for reused capabilities, requires actual test execution for `L3+` maturity claims, and explicitly discloses unexecuted checks.
- [x] **Automated Verification:** Verified via `ruff format --check .`, `ruff check .`, and `pytest -q` in CI (`python-checks`, `secret-scan`, `trivy-scan`, `builder-preview-e2e`).

## Disclosed Unexecuted Checks & Limitations
- Local developer environments without external scanner binaries (`gitleaks`, `semgrep`, `trivy`, `syft`, `nuclei`) report those scanners as `missing` rather than clean; full security gate enforcement requires CI or container environments with pinned scanners installed.
- Seed-corpus repository tests are not executed unless explicitly run in an isolated worker environment and passed via `verified_test_repos`; discovered-only test suites are capped at `L2` maturity.
- Estimates and projected benchmarks are separated from measured runtimes (`measured_elapsed_seconds`).
