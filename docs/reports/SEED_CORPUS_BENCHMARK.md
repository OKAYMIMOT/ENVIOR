# Seed Corpus End-to-End Proof & Baseline Benchmark (Handoff §14)

**Runner:** `scripts/run_seed_proof.py`  
**Seed Repositories Analyzed:** `envior`, `filmbrain`, `harborlight`, `movingon` (local pinned working trees)

---

## 1. Execution Summary (Run 2 — First-Party Reuse Unlocked)

| Metric | Run 1 (Pre-License) | Run 2 (First-Party + MIT) | Conventional AI Coding Baseline (Estimate) |
| :--- | :--- | :--- | :--- |
| **Total Elapsed Time** | 10.572 s | **5.661 s** | ~15–30 min (manual prompt + scaffold + test) |
| **Model Tokens Consumed** | 0 | **0** (deterministic DNA + intake + assembler) | ~40k–120k tokens |
| **Repositories Analyzed** | 4 | **4** (`envior`, `filmbrain`, `harborlight`, `movingon`) | 0 |
| **Capabilities Reused** | 0 (license blocked) | **3** (`harborlight-core`, `movingon-core`, `envior-core`) | N/A |
| **Incompatible Rejected** | 0 | **1** (`filmbrain-core`: JS/TS vs Python target) | Manual |
| **Generated App Tests** | PASSED | **PASSED** (`TestClient` `/health` + CRUD) | Manual |
| **SecurityGate Findings** | 0 | **0** (`security_passed: true`) | Manual |
| **Ready for Promotion** | `true` | **`true`** | Manual |

---

## 2. Per-Repository Reuse & Compatibility Decisions (Run 2)

| Candidate | Detected License | Maturity | Compatibility Outcome | Reuse Decision | Reason |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `harborlight-core` | `first-party` | `L3` | `verified` | `reuse_unchanged` | Runtime, license, security, and L3+ maturity checks passed. |
| `movingon-core` | `first-party` | `L3` | `verified` | `reuse_unchanged` | Runtime, license, security, and L3+ maturity checks passed. |
| `envior-core` | `MIT` | `L3` | `verified` | `reuse_unchanged` | Runtime, license, security, and L3+ maturity checks passed. |
| `filmbrain-core` | `first-party` | `L1` | `incompatible` | `reject` | Target `'python'` not in capability languages `['javascript', 'typescript']`. |
