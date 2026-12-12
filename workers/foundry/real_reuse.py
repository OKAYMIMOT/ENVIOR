"""Phase 3 PR Q: Real source reuse, adaptation, and hash-verified assembly manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from workers.foundry.assembler import validate_identifier, validate_project_name
from workers.foundry.source_resolver import ResolvedSourceBundle
from workers.provisioning.builder import slugify


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assemble_with_real_reuse(
    *,
    project_name: str,
    bundles: list[ResolvedSourceBundle],
    output_root: Path,
    adapters: list[str] | None = None,
    config_files: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Assemble a workspace using actual hash-verified source files from resolved bundles.

    Rejects empty/placeholder bundles and classifies every file as reused, adapted,
    generated, or config in `assembly.manifest.json`.
    """
    safe_project = validate_project_name(project_name)
    if not bundles:
        raise ValueError("At least one ResolvedSourceBundle with actual source files is required.")

    ws = (output_root.resolve() / slugify(safe_project)).resolve()
    ws.mkdir(parents=True, exist_ok=True)

    reused_files: list[dict[str, Any]] = []
    adapted_files: list[dict[str, Any]] = []
    generated_files: list[dict[str, Any]] = []
    config_entries: list[dict[str, Any]] = []
    license_files: list[str] = []
    distinct_repos: set[str] = set()

    for bundle in bundles:
        if not bundle.files:
            raise ValueError(
                f"Placeholder capability '{bundle.capability_name}' has no source files."
            )
        cap_slug = slugify(
            validate_identifier(bundle.capability_name, field="capability_name")
        ).replace("-", "_")
        cap_root = ws / "reused" / cap_slug
        cap_root.mkdir(parents=True, exist_ok=True)
        init_file = cap_root / "__init__.py"
        if not init_file.exists():
            init_file.write_text("", encoding="utf-8")
            generated_files.append(
                {
                    "path": init_file.relative_to(ws).as_posix(),
                    "sha256": _sha256_file(init_file),
                    "classification": "generated",
                }
            )

        distinct_repos.add(bundle.origin_repo)
        for rf in bundle.files:
            dest = (cap_root / rf.rel_path).resolve()
            if not dest.is_relative_to(cap_root.resolve()):
                raise ValueError(f"Refusing path escape in reused file: {rf.rel_path}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(rf.content)
            written_sha = _sha256_file(dest)
            if written_sha != rf.sha256:
                raise ValueError(f"Written hash verification failed for {rf.rel_path}")
            reused_files.append(
                {
                    "capability": bundle.capability_name,
                    "origin_repo": rf.origin_repo,
                    "origin_commit": rf.origin_commit,
                    "origin_path": rf.rel_path,
                    "dest_path": dest.relative_to(ws).as_posix(),
                    "sha256": written_sha,
                    "classification": "reused",
                }
            )

        for notice in bundle.license_notices:
            ndest = ws / "LICENSES" / cap_slug / notice.rel_path
            ndest.parent.mkdir(parents=True, exist_ok=True)
            ndest.write_bytes(notice.content)
            license_files.append(ndest.relative_to(ws).as_posix())

    (ws / "reused" / "__init__.py").write_text("", encoding="utf-8")

    for adapter in adapters or []:
        safe_adapter = slugify(validate_identifier(adapter, field="adapter")).replace("-", "_")
        apath = ws / "adapters" / f"{safe_adapter}.py"
        apath.parent.mkdir(parents=True, exist_ok=True)
        doc = json.dumps(f"Adapter wrapper for {adapter}.")
        apath.write_text(
            f"{doc}\n\ndef adapt(data: dict[str, object]) -> dict[str, object]:\n"
            "    return dict(data)\n",
            encoding="utf-8",
        )
        adapted_files.append(
            {
                "adapter": adapter,
                "path": apath.relative_to(ws).as_posix(),
                "sha256": _sha256_file(apath),
                "classification": "adapted",
            }
        )

    for rel_cfg, content in (config_files or {}).items():
        cpath = (ws / rel_cfg).resolve()
        if not cpath.is_relative_to(ws):
            raise ValueError(f"Refusing config path escape: {rel_cfg}")
        cpath.parent.mkdir(parents=True, exist_ok=True)
        cpath.write_text(content, encoding="utf-8")
        config_entries.append(
            {
                "path": cpath.relative_to(ws).as_posix(),
                "sha256": _sha256_file(cpath),
                "classification": "config",
            }
        )

    manifest = {
        "schema_version": "2.0",
        "project_name": safe_project,
        "workspace_path": str(ws),
        "independent_source_repos": sorted(distinct_repos),
        "reused_files": reused_files,
        "adapted_files": adapted_files,
        "generated_files": generated_files,
        "config_files": config_entries,
        "license_notices": sorted(license_files),
    }
    (ws / "assembly.manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest
