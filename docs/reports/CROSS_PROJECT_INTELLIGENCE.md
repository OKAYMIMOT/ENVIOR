# Cross-Project Software Intelligence Synthesis (`Harborlight`, `MovingOn`, `Filmbrain`, `ENVIOR`)

**Live Catalog:** `https://enviorlab.app` (`RDS PostgreSQL 16`)

| Project | Repo ID | Languages | Routes | Models | Tests | Caps Extracted | Security | Memory ID |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Harborlight** | `dd8bec4b-8589-4bdf-9b56-f365dde46fa0` | JS, Python, Terraform | 90 | 12 | 13 | 3 | `0` findings | `d29f51fb-ebc4-4dd4-bfe5-44cc1316ecf2` |
| **MovingOn** | `efa66dae-5aff-49e8-bc48-4a6dc1452240` | JS, Python, TS | 53 | 65 | 20 | 3 | `0` findings | `820099be-166b-4884-ac8c-dcfe60d1c7ff` |
| **Filmbrain** | `e9700dfa-af11-494c-b979-341cc4fa9179` | JS, TS | 0 | 0 | 0 | 0 | `0` findings | `92147e10-7b90-4aa4-9d01-24a804c1da8e` |
| **ENVIOR** | `b31ddc16-1ad6-4308-aefd-e7f402a3315e` | Python, TS, Terraform | 50+ | 12+ | 91 | 3 | `0` findings | — |

## Key Learnings Saved to Engineering Memory
1. **Python/FastAPI Reuse Ready:** `Harborlight` (90 routes, 12 models), `MovingOn` (53 routes, 65 models), and `ENVIOR` share compatible Python/FastAPI stacks and automated `pytest` suites.
2. **JS/TS Adapter Boundary:** `Filmbrain` is a pure JS/TS stack; Envior's Compatibility Engine correctly flags it `incompatible` for Python-only targets unless wrapped behind an HTTP/API adapter.
3. **Next Recommended Composition:** Combine `Harborlight` (intake/fulfillment) + `MovingOn` (item classification/pricing) + `ENVIOR` (RBAC/audit/SecurityGate) into a unified operations service.
