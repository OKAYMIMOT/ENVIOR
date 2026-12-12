"""Phase 1 PR H: Structural Software DNA (module maps, dependency edges, entrypoints, config)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from workers.intelligence.language_adapters import LanguageAdapterRegistry
from workers.intelligence.snapshot import create_repository_snapshot

_ENV_VAR_RE = re.compile(
    r"""(?:os\.getenv\(\s*['"]([A-Z0-9_]+)['"]|os\.environ(?:\.get)?\[\s*['"]([A-Z0-9_]+)['"]|process\.env\.([A-Z0-9_]+))"""
)
_BUILD_FILES: frozenset[str] = frozenset(
    {
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "pyproject.toml",
        "package.json",
        "Makefile",
    }
)


def build_structural_dna(
    repo_path: Path,
    *,
    repo_url: str = "",
    commit_sha: str | None = None,
    registry: LanguageAdapterRegistry | None = None,
) -> dict[str, Any]:
    """Build an evidence-linked Structural Software DNA graph for a repository."""
    reg = registry or LanguageAdapterRegistry()
    snapshot = create_repository_snapshot(repo_path, repo_url=repo_url, commit_sha=commit_sha)
    root = repo_path.resolve()

    modules: list[dict[str, Any]] = []
    dependency_edges: list[dict[str, Any]] = []
    entrypoints: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []
    models: list[dict[str, Any]] = []
    migrations: list[str] = []
    config_requirements: list[dict[str, str]] = []
    build_deployment: list[str] = []
    coverage_counts: dict[str, int] = {
        "full": 0,
        "partial": 0,
        "unsupported": 0,
        "parse_error": 0,
    }

    seen_env_vars: set[tuple[str, str]] = set()

    for sf in snapshot.files:
        fpath = root / sf.path
        name = fpath.name

        if name in _BUILD_FILES or sf.path.startswith(".github/workflows/"):
            build_deployment.append(sf.path)
        if "migrations" in fpath.parts or "alembic/versions" in sf.path or fpath.suffix == ".sql":
            migrations.append(sf.path)

        res = reg.analyze_file(fpath, sf.path)
        coverage_counts[res.coverage_status] = coverage_counts.get(res.coverage_status, 0) + 1

        if res.coverage_status in {"full", "partial"}:
            modules.append(
                {
                    "path": sf.path,
                    "language": res.language,
                    "parser_version": res.parser_version,
                    "coverage_status": res.coverage_status,
                    "symbol_count": len(res.symbols),
                    "symbols": list(res.symbols),
                    "imports": list(res.imports),
                }
            )
            for imp in res.imports:
                dependency_edges.append(
                    {
                        "source": sf.path,
                        "target": imp,
                        "kind": "import",
                        "confidence": "observed",
                        "evidence": sf.path,
                    }
                )
            routes.extend(res.routes)
            models.extend(res.models)

            text = fpath.read_text(encoding="utf-8", errors="ignore")
            if name in {"main.py", "app.py", "server.py", "index.ts", "index.js"} or (
                'if __name__ == "__main__"' in text or "if __name__ == '__main__'" in text
            ):
                entrypoints.append(
                    {
                        "path": sf.path,
                        "confidence": "observed" if "__main__" in text else "inferred",
                        "evidence": sf.path,
                    }
                )
            for m in _ENV_VAR_RE.finditer(text):
                var = m.group(1) or m.group(2) or m.group(3)
                if var and (var, sf.path) not in seen_env_vars:
                    seen_env_vars.add((var, sf.path))
                    line = text.count("\n", 0, m.start()) + 1
                    config_requirements.append({"name": var, "evidence": f"{sf.path}:{line}"})

    return {
        "schema_version": "3.0",
        "snapshot_id": snapshot.snapshot_id,
        "commit_sha": snapshot.commit_sha,
        "modules": modules,
        "dependency_edges": dependency_edges,
        "entrypoints": entrypoints,
        "routes": routes,
        "models": models,
        "migrations": sorted(set(migrations)),
        "config_requirements": config_requirements,
        "build_deployment": sorted(set(build_deployment)),
        "coverage": coverage_counts,
    }
