"""Cross-project dissector & reusable component catalog (local repos, GitHub, NotebookLM)."""

from __future__ import annotations

import re
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from workers.provisioning.builder import slugify

VALID_CATEGORIES = frozenset(
    {"feature", "foundation", "skill", "plugin", "extension", "workflow", "template"}
)
VALID_SOURCE_TYPES = frozenset({"local_repo", "github", "notebooklm"})


@dataclass(frozen=True)
class ReusableComponent:
    id: str
    source_project: str
    source_type: str  # local_repo | github | notebooklm
    source_ref: str  # local path, GitHub URL, or NotebookLM notebook ID/URL
    category: str  # feature | foundation | skill | plugin | extension | workflow | template
    name: str
    summary: str
    tags: tuple[str, ...] = field(default_factory=tuple)
    files: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["tags"] = list(self.tags)
        data["files"] = list(self.files)
        return data


def _tokens(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9]+", text.lower()) if len(t) >= 2}


def _first_heading_or_line(path: Path, fallback: str) -> str:
    try:
        for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip().lstrip("#").strip()
            if line and not line.startswith("---"):
                return line[:160]
    except OSError:
        pass
    return fallback


def dissect_local_repo(repo_path: Path, project_name: str | None = None) -> list[ReusableComponent]:
    """Scan a local repo for reusable skills, plugins, workflows, foundations, and features."""
    root = repo_path.resolve()
    if not root.exists() or not root.is_dir():
        return []
    proj = slugify(project_name or root.name)
    found: list[ReusableComponent] = []
    seen_ids: set[str] = set()

    def add(
        category: str,
        name: str,
        summary: str,
        files: list[str],
        extra_tags: list[str] | None = None,
    ) -> None:
        comp_id = f"{proj}:{category}:{slugify(name)}"
        if comp_id in seen_ids:
            return
        seen_ids.add(comp_id)
        tags = sorted(_tokens(f"{proj} {category} {name} {summary} {' '.join(extra_tags or [])}"))
        found.append(
            ReusableComponent(
                id=comp_id,
                source_project=proj,
                source_type="local_repo",
                source_ref=str(root),
                category=category,
                name=name,
                summary=summary,
                tags=tuple(tags),
                files=tuple(sorted(set(files))),
            )
        )

    # 1. Skills (.agents/skills/*/SKILL.md or skills/*/SKILL.md)
    for skill_base in (root / ".agents" / "skills", root / "skills"):
        if skill_base.is_dir():
            for skill_md in sorted(skill_base.glob("*/SKILL.md")):
                rel = skill_md.relative_to(root).as_posix()
                add(
                    "skill",
                    skill_md.parent.name,
                    _first_heading_or_line(skill_md, f"Skill {skill_md.parent.name}"),
                    [rel],
                    ["skill", "agent"],
                )

    # 2. Plugins & Extensions
    for plugin_base in (root / ".agents" / "plugins", root / "plugins"):
        if plugin_base.is_dir():
            for entry in sorted(plugin_base.iterdir()):
                if entry.name.startswith("."):
                    continue
                rel = entry.relative_to(root).as_posix()
                add("plugin", entry.name, f"Plugin from {proj}: {entry.name}", [rel], ["plugin"])

    for ext_base in (root / "extensions", root / ".agents" / "extensions"):
        if ext_base.is_dir():
            for entry in sorted(ext_base.iterdir()):
                if entry.name.startswith("."):
                    continue
                rel = entry.relative_to(root).as_posix()
                add(
                    "extension",
                    entry.name,
                    f"Extension from {proj}: {entry.name}",
                    [rel],
                    ["extension"],
                )

    # 3. GitHub Actions Workflows
    wf_dir = root / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))):
            rel = wf.relative_to(root).as_posix()
            add(
                "workflow",
                wf.stem,
                _first_heading_or_line(wf, f"CI/CD workflow {wf.stem}"),
                [rel],
                ["ci", "cd", "github-actions"],
            )

    # 4. Foundations (Docker, Compose, IaC, Makefile, pyproject)
    foundation_files = [
        name
        for name in ("Dockerfile", "docker-compose.yml", "Makefile", "pyproject.toml")
        if (root / name).is_file()
    ]
    if foundation_files:
        add(
            "foundation",
            f"{proj}-runtime-foundation",
            f"Core runtime/build foundation ({', '.join(foundation_files)})",
            foundation_files,
            ["docker", "build", "foundation"],
        )

    for infra_base in (root / "infrastructure", root / "infra"):
        if infra_base.is_dir():
            tf_files = [p.relative_to(root).as_posix() for p in sorted(infra_base.rglob("*.tf"))]
            if tf_files:
                add(
                    "foundation",
                    f"{proj}-iac",
                    f"Infrastructure-as-Code modules ({len(tf_files)} .tf files)",
                    tf_files[:20],
                    ["iac", "opentofu", "terraform", "aws"],
                )

    # 5. Templates
    tmpl_dir = root / "templates"
    if tmpl_dir.is_dir():
        for manifest in sorted(tmpl_dir.glob("*/manifest.yaml")):
            rel = manifest.relative_to(root).as_posix()
            add(
                "template",
                manifest.parent.name,
                f"Project manifest template: {manifest.parent.name}",
                [rel],
                ["template", "manifest"],
            )

    # 6. Reusable Features (apps/*, workers/*, packages/*)
    for group in ("apps", "workers", "packages"):
        gdir = root / group
        if not gdir.is_dir():
            continue
        for sub in sorted(gdir.iterdir()):
            if not sub.is_dir() or sub.name.startswith((".", "_")):
                continue
            rel_files = [
                p.relative_to(root).as_posix()
                for p in sorted(sub.rglob("*"))
                if p.is_file()
                and "__pycache__" not in p.parts
                and "node_modules" not in p.parts
                and "dist" not in p.parts
            ]
            if rel_files:
                add(
                    "feature",
                    f"{group}-{sub.name}",
                    f"Reusable {group[:-1]} module '{sub.name}' ({len(rel_files)} files)",
                    rel_files[:25],
                    [group, sub.name],
                )

    return found


def recommend_components(
    components: list[ReusableComponent],
    query: str = "",
    manifest: dict[str, Any] | None = None,
    categories: list[str] | None = None,
    limit: int = 10,
) -> list[tuple[ReusableComponent, int]]:
    """Rank reusable components by keyword overlap against a query and/or project manifest."""
    wanted: set[str] = set(_tokens(query))
    if manifest:
        proj = manifest.get("project", {})
        build = manifest.get("build", {})
        wanted |= _tokens(str(proj.get("name", "")))
        wanted |= _tokens(str(proj.get("description", "")))
        wanted |= _tokens(str(build.get("stack", "")))
        wanted |= _tokens(str(build.get("template", "")))
        for svc in manifest.get("services", []):
            if isinstance(svc, dict):
                wanted |= _tokens(str(svc.get("name", "")))
                wanted |= _tokens(str(svc.get("type", "")))

    cat_filter = set(categories) if categories else None
    scored: list[tuple[ReusableComponent, int]] = []
    for comp in components:
        if cat_filter and comp.category not in cat_filter:
            continue
        comp_tokens = set(comp.tags) | _tokens(f"{comp.name} {comp.summary} {comp.category}")
        score = len(wanted & comp_tokens) if wanted else 1
        if score > 0:
            scored.append((comp, score))
    scored.sort(key=lambda item: (-item[1], item[0].id))
    return scored[:limit]


def incorporate_components(
    selected: list[ReusableComponent],
    target_dir: Path,
) -> list[str]:
    """Copy local reusable files into `target_dir/reused/` and write `REUSED_COMPONENTS.md`."""
    target_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    lines = ["# Reused Components", ""]

    for comp in selected:
        lines.append(f"## {comp.name} (`{comp.id}`)")
        lines.append(f"- **Source Project:** {comp.source_project} ({comp.source_type})")
        lines.append(f"- **Source Ref:** {comp.source_ref}")
        lines.append(f"- **Category:** {comp.category}")
        lines.append(f"- **Summary:** {comp.summary}")
        if comp.source_type == "local_repo":
            src_root = Path(comp.source_ref)
            dest_base = target_dir / "reused" / comp.source_project / slugify(comp.name)
            copied: list[str] = []
            for rel in comp.files:
                src_file = src_root / rel
                if src_file.is_file():
                    dest_file = dest_base / rel
                    dest_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dest_file)
                    rel_out = dest_file.relative_to(target_dir).as_posix()
                    copied.append(rel_out)
                    written.append(rel_out)
            if copied:
                lines.append(f"- **Incorporated Files:** {', '.join(copied[:10])}")
        lines.append("")

    doc_path = target_dir / "REUSED_COMPONENTS.md"
    doc_path.write_text("\n".join(lines), encoding="utf-8")
    written.append("REUSED_COMPONENTS.md")
    return sorted(set(written))
