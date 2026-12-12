# ENVIOR — Software Intelligence Foundry & POC Lab

An **API + CLI-first AI Software Foundry** that analyzes repositories into evidence-linked Software DNA, curates a provenance-verified Capability Catalog, plans and assembles runnable applications with CycloneDX SBOMs, and validates them in isolated POC environments.

- **Live Control Plane:** `https://enviorlab.app`
- **Product Vision:** [docs/product/PRODUCT_VISION.md](docs/product/PRODUCT_VISION.md)
- **System Architecture:** [docs/architecture/SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md)
- **Operator Runbook:** [docs/operations/RUNBOOK.md](docs/operations/RUNBOOK.md)
- **Agent Instructions:** [AGENTS.md](AGENTS.md)

## Quickstart (`envior` CLI)

```powershell
# 1. Configure CLI against live https://enviorlab.app
python -m packages.envior_cli.cli auth configure --url https://enviorlab.app --token <API_TOKEN>

# 2. Verify health & run live E2E smoke suite
python -m packages.envior_cli.cli health
python -m scripts.smoke_live

# 3. Register, analyze, and extract capabilities from a repository
python -m packages.envior_cli.cli repo add my-repo "" --source-url https://github.com/OKAYMIMOT/envior
python -m packages.envior_cli.cli repo analyze <REPO_ID>
python -m packages.envior_cli.cli repo extract <REPO_ID>

# 4. Run Requirements Intake & Composition Planner
python -m packages.envior_cli.cli intake inventory-ops "Build an inventory platform with RBAC"
python -m packages.envior_cli.cli plan inventory-ops "Multi-tenant inventory API"
```

## MCP Server (for Antigravity / AI Agents)

```powershell
python -m packages.envior_mcp.server
```

## Local Development & Testing

```powershell
ruff format --check apps workers packages tests scripts
ruff check apps workers packages tests scripts
mypy packages
pytest -q
```
