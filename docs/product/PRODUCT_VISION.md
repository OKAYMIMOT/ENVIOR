# Envior — Product Vision

**Envior** is a CLI + API-first **AI Software Intelligence Foundry & POC Infrastructure** platform:

> **Understand → Evaluate → Plan → Compose → Execute → Validate → Learn**

## Three Primary Pillars (Implemented in `v1.0.0`)
1. **Software Intelligence:** Hook-disabled remote/local repository ingestion (`workers/intelligence/repo_fetcher.py`), evidence-linked Software DNA v2 (`dna_analyzer.py`), automated capability extraction (`extractor.py`), formal Capability Catalog with `L0–L5` maturity, promotion/supersession & hard license/security gates (`capability_routes.py`), and contradiction-preserving Engineering Memory (`memory_routes.py`).
2. **Software Foundry:** Structured Requirements Intake (`intake.py`), deterministic Compatibility Engine (`compatibility.py`), reuse-first Composition Manifest planner (`planner.py`), runnable FastAPI Workspace Assembler with CycloneDX SBOM & `PROVENANCE.md` (`assembler.py`), path-bounded AI repair loop (`model_gateway.py`: Ollama local + Gemini remote fallback), and Project Evolution Engine (`evolution.py`).
3. **POC Lab:** Isolated integration test harness (`integration_harness.py`), `SecurityGate` & compliance evidence bundles, collision-safe AWS ECS Fargate previews, SQS async job worker with RDS status sync & S3 artifact archiving (`sqs_worker.py`), and production CloudWatch alarms.

## Authoritative References
- [AGENTS.md](../../AGENTS.md)
- [CURRENT_AGENT_HANDOFF.md](../handoffs/CURRENT_AGENT_HANDOFF.md)
- [SYSTEM_ARCHITECTURE.md](../architecture/SYSTEM_ARCHITECTURE.md)
- [RUNBOOK.md](../operations/RUNBOOK.md)
