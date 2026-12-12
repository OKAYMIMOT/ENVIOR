# ADR-001: CLI + API-First Authoritative Architecture

**Status:** Accepted & Implemented (`v1.0.0`)  
**Date:** 2026-12-11

## Context
Building Envior primarily as a browser web application caused disproportionate engineering effort to go into web plumbing (CORS, browser OAuth, UI state) rather than core Software Intelligence, Foundry composition, and POC Lab execution.

## Decision
1. The **FastAPI Control Plane (`/api/v1`)** is the single authoritative interface and owns all persistence, RBAC, audit logging, and AWS orchestration.
2. The **`envior` CLI** (`packages/envior_cli/cli.py`), **MCP stdio server** (`packages/envior_mcp/server.py`), and **Dashboard** (`apps/dashboard`) are strictly thin API clients with zero duplicated business logic.
3. Production CLI/CI authentication uses Bearer API tokens (`ENVIOR_AUTH_MODE=token`) injected from AWS Secrets Manager rather than browser-coupled OAuth flows.

## Consequences
- Every feature is immediately usable by developers, CI/CD pipelines, and AI agents (Antigravity) through the same versioned API contract.
- Security boundaries and allowlists are enforced in backend code, never prompts alone.
