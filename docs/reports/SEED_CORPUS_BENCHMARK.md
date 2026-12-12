# Seed Corpus End-to-End Proof & Baseline Benchmark (Handoff §14)

**Executed:** 2026-12-12  
**Runner:** `scripts/run_seed_proof.py`  
**Seed Repositories Analyzed:** `envior`, `filmbrain`, `harborlight`, `movingon` (local pinned working trees)

---

## 1. Execution Summary

| Metric | Envior Foundry Run | Conventional AI Coding Baseline (Estimate) |
| :--- | :--- | :--- |
| **Total Elapsed Time** | **10.572 s** | ~15–30 min (manual prompt + scaffold + test) |
| **Model Tokens Consumed** | **0** (deterministic DNA + intake + assembler) | ~40k–120k tokens |
| **Repositories Analyzed** | 4 (`envior`, `filmbrain`, `harborlight`, `movingon`) | 0 (no cross-repo provenance) |
| **Capabilities Reused** | **0** (blocked honestly by hard license gate) | N/A |
| **Generated App Tests** | **PASSED** (`TestClient` `/health` + CRUD) | Manual |
| **SecurityGate Findings** | **0** (`security_passed: true`) | Manual |
| **Ready for Promotion** | **`true`** | Manual |

---

## 2. Hard License Policy Gate Evidence (Honest Reuse Decision)

All 4 seed repositories were analyzed by `workers/intelligence/dna_analyzer.py` (v2.0.0):

| Candidate | Detected Maturity | Detected License | Compatibility Outcome | Reuse Decision | Reason |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `harborlight-core` | `L3` | `unknown` | `blocked` | `reject` | License `'unknown'` is blocked or requires legal review. |
| `movingon-core` | `L3` | `unknown` | `blocked` | `reject` | License `'unknown'` is blocked or requires legal review. |
| `filmbrain-core` | `L1` | `unknown` | `blocked` | `reject` | License `'unknown'` is blocked or requires legal review. |
| `envior-core` | `L3` | `unknown` | `blocked` | `reject` | License `'unknown'` is blocked or requires legal review. |

**Key Takeaway:** Per Handoff §5.6 & §14.2 (*"Do not force reuse simply to make the demo appear successful"*), Envior's hard policy gate correctly blocked reuse because none of the 4 repositories currently contains a `LICENSE` file. Adding explicit `LICENSE` files (e.g., MIT) to first-party repos will immediately unlock `reuse_unchanged` / `adapter` composition on subsequent runs.
