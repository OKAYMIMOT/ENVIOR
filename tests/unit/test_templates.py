"""Validate all starter project templates against schema v1.0."""

from pathlib import Path

import yaml

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"


def test_all_template_manifests_parse_and_have_required_keys() -> None:
    manifests = list(TEMPLATES_DIR.glob("*/manifest.yaml"))
    assert len(manifests) == 4
    for manifest_path in manifests:
        data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        assert data["schema_version"] == "1.0"
        assert data["network"]["project_isolation"] is True
