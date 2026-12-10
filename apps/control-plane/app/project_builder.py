"""Build downloadable project starter bundles from the built-in manifests."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import yaml

from packages.manifest_schema.validator import validate_manifest

_TEMPLATES_DIR = Path(__file__).resolve().parents[3] / "templates"


def list_project_scaffold_templates() -> list[dict[str, str]]:
    """Return built-in starter templates with their manifest metadata."""
    templates: list[dict[str, str]] = []
    for manifest_path in sorted(_TEMPLATES_DIR.glob("*/manifest.yaml")):
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        validate_manifest(manifest)
        templates.append(
            {
                "slug": manifest_path.parent.name,
                "name": manifest["project"]["name"],
                "description": manifest["project"].get("description", ""),
            }
        )
    return templates


def build_project_scaffold(
    template_slug: str,
    project_id: str,
    name: str,
    owner_team: str,
    description: str,
) -> bytes:
    """Create a ZIP containing a customized manifest and service starter notes."""
    manifest_path = _TEMPLATES_DIR / template_slug / "manifest.yaml"
    if not manifest_path.is_file() or manifest_path.parent.parent != _TEMPLATES_DIR:
        raise FileNotFoundError(f"Unknown project template: {template_slug}")

    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    validate_manifest(manifest)
    manifest["project"].update(
        {
            "id": project_id,
            "name": name,
            "owner_team": owner_team,
            "description": description,
        }
    )
    validate_manifest(manifest)
    manifest_yaml = yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)
    archive = BytesIO()
    with ZipFile(archive, mode="w", compression=ZIP_DEFLATED) as bundle:
        bundle.writestr(f"{project_id}/manifest.yaml", manifest_yaml)
        bundle.writestr(
            f"{project_id}/README.md",
            (
                f"# {name}\n\n{description}\n\n"
                "This starter bundle was generated from an ENVIOR project manifest. "
                "Implement the declared services, then validate `manifest.yaml` "
                "before provisioning an environment.\n"
            ),
        )
        for index, service in enumerate(manifest["services"], start=1):
            notes = (
                f"# {service['name']}\n\n"
                f"Service type: `{service['type']}`\n\n"
                "Implement this service according to the project manifest and add "
                "its runtime configuration to the deployment file.\n"
            )
            bundle.writestr(
                f"{project_id}/services/service-{index}/README.md",
                notes,
            )
    return archive.getvalue()
