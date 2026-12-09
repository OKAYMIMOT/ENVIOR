"""Validate project manifests against the formal JSON Schema v1.0."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import yaml

_SCHEMA_PATH = Path(__file__).with_name("schema_v1.json")


def load_schema() -> dict[str, Any]:
    """Load the canonical project manifest JSON Schema."""
    with _SCHEMA_PATH.open("r", encoding="utf-8") as handle:
        data: dict[str, Any] = json.load(handle)
        return data


def validate_manifest(manifest: dict[str, Any]) -> None:
    """Validate a parsed manifest dictionary against schema v1.0."""
    schema = load_schema()
    jsonschema.validate(instance=manifest, schema=schema)


def validate_manifest_yaml(raw_yaml: str) -> dict[str, Any]:
    """Parse YAML and validate it against schema v1.0."""
    parsed = yaml.safe_load(raw_yaml)
    if not isinstance(parsed, dict):
        raise ValueError("Manifest YAML must parse to a mapping/object.")
    validate_manifest(parsed)
    return parsed
