# Contributing to Universal POC Lab

## Development Standards

- **Branching:** `main` is protected. All changes go through pull requests from feature branches (`feat/...`, `fix/...`, `docs/...`, `infra/...`).
- **Python:** Type-annotated, formatted/linted with `ruff`, type-checked with `mypy`, tested with `pytest`.
- **Infrastructure:** All cloud changes must be defined in OpenTofu under `infrastructure/` with separate `plan` and `apply` stages.
- **Security:** Never commit secrets, API keys, or credentials. Pre-commit hooks (`gitleaks`, `ruff`) must pass before pushing.

## Local Workflow

```bash
make install
make check
```
