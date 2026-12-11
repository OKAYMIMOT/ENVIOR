"""Phase 3: Deterministic, evidence-linked Software DNA static analyzer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

ANALYZER_VERSION = "1.0.0"
MAX_FILES = 2000
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".terraform",
}
SECRET_FILENAMES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
LANG_MAP = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".tf": "Terraform/OpenTofu",
    ".go": "Go",
    ".rs": "Rust",
}


def analyze_repository(
    repo_path: Path,
    *,
    name: str,
    source_url: str = "",
    commit_sha: str = "HEAD",
) -> dict[str, Any]:
    """Statically analyze a repository directory and return evidence-linked Software DNA."""
    if not repo_path.is_dir():
        raise ValueError(f"Repository path does not exist: {repo_path}")

    languages: set[str] = set()
    manifests: list[str] = []
    dockerfiles: list[str] = []
    test_files: list[str] = []
    api_files: list[str] = []
    license_file: str | None = None
    file_count = 0
    truncated = False

    for path in sorted(repo_path.rglob("*")):
        rel_parts = path.relative_to(repo_path).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if not path.is_file():
            continue
        if path.name in SECRET_FILENAMES or path.suffix in {".pem", ".key"}:
            continue

        file_count += 1
        if file_count > MAX_FILES:
            truncated = True
            break

        rel = "/".join(rel_parts)
        lang = LANG_MAP.get(path.suffix.lower())
        if lang:
            languages.add(lang)
        if path.name in {"pyproject.toml", "package.json", "requirements.txt", "go.mod"}:
            manifests.append(rel)
        if "dockerfile" in path.name.lower() or path.name == "docker-compose.yml":
            dockerfiles.append(rel)
        if path.name.lower().startswith("license"):
            license_file = rel
        if "tests" in rel_parts or path.name.startswith("test_"):
            test_files.append(rel)
        if path.name.endswith("_routes.py") or path.name == "main.py":
            api_files.append(rel)

    limitations: list[str] = []
    if not license_file:
        limitations.append("No LICENSE file detected; reuse requires manual license review.")
    if not test_files:
        limitations.append("No automated test files detected.")
    if truncated:
        limitations.append(f"Static inventory truncated at {MAX_FILES} files.")

    return {
        "schema_version": "1.0",
        "analyzer_version": ANALYZER_VERSION,
        "identity": {
            "name": name,
            "source_url": source_url,
            "commit_sha": commit_sha,
            "license": "detected" if license_file else "unknown",
            "license_evidence": license_file,
            "confidence": "observed",
        },
        "technology": {
            "languages": sorted(languages),
            "manifests": manifests,
            "confidence": "observed",
        },
        "structure": {
            "files_scanned": min(file_count, MAX_FILES),
            "truncated": truncated,
            "confidence": "observed",
        },
        "interfaces": {
            "api_files": api_files[:50],
            "confidence": "inferred",
        },
        "quality": {
            "test_file_count": len(test_files),
            "sample_tests": test_files[:20],
            "confidence": "observed",
        },
        "deployment": {
            "container_files": dockerfiles[:20],
            "confidence": "observed",
        },
        "limitations": limitations,
    }
