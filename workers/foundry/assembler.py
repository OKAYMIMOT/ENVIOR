"""Workspace Assembler: materialize a runnable isolated workspace from a Composition Manifest."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from workers.provisioning.builder import slugify


def assemble_workspace(
    *,
    manifest: dict[str, Any],
    output_root: Path,
    source_roots: dict[str, Path] | None = None,
) -> dict[str, Any]:
    """Create an isolated workspace from a Composition Manifest v1.0."""
    project_name = str(manifest.get("project_name", "composed-app"))
    slug = slugify(project_name)
    workspace_dir = output_root / slug
    workspace_dir.mkdir(parents=True, exist_ok=True)

    src_map = source_roots or {}
    copied_capabilities: list[str] = []
    generated_adapters: list[str] = []

    cap_dir = workspace_dir / "capabilities"
    cap_dir.mkdir(exist_ok=True)
    for cap in manifest.get("selected_capabilities", []):
        name = str(cap.get("capability_name", "unnamed"))
        target = cap_dir / slugify(name)
        src = src_map.get(name)
        if src and src.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(src, target)
        else:
            target.mkdir(exist_ok=True)
            (target / "__init__.py").write_text(f'"""Capability: {name}."""\n', encoding="utf-8")
        copied_capabilities.append(name)

    adapters_dir = workspace_dir / "adapters"
    adapters_dir.mkdir(exist_ok=True)
    for adapter in manifest.get("required_adapters", []):
        safe_name = slugify(str(adapter)).replace("-", "_")
        adapter_file = adapters_dir / f"{safe_name}.py"
        adapter_file.write_text(
            f'"""Auto-generated adapter stub for {adapter}."""\n\n'
            f"def adapt(payload: dict[str, object]) -> dict[str, object]:\n"
            f"    return dict(payload)\n",
            encoding="utf-8",
        )
        generated_adapters.append(adapter_file.relative_to(workspace_dir).as_posix())

    (workspace_dir / "composition.manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    (workspace_dir / "README.md").write_text(
        f"# {project_name}\n\nAssembled by Envior Software Foundry.\n",
        encoding="utf-8",
    )
    tests_dir = workspace_dir / "tests"
    tests_dir.mkdir(exist_ok=True)
    (tests_dir / "test_smoke.py").write_text(
        "def test_workspace_assembled() -> None:\n    assert True\n",
        encoding="utf-8",
    )

    return {
        "project_name": project_name,
        "workspace_path": str(workspace_dir),
        "copied_capabilities": copied_capabilities,
        "generated_adapters": generated_adapters,
        "manifest_path": str(workspace_dir / "composition.manifest.json"),
    }
