"""Unit tests for project manifest schema v1.0 and environment lifecycle."""

import jsonschema
import pytest

from packages.common_models import (
    EnvironmentState,
    InvalidStateTransitionError,
    validate_transition,
)
from packages.manifest_schema import validate_manifest_yaml

VALID_MANIFEST_YAML = """
schema_version: "1.0"
project:
  id: "harborlight"
  name: "Harborlight"
  description: "Frontend, API, database, AI services"
  owner_team: "platform-team"
runtime:
  provider: aws
  orchestrator: ecs
  deployment_file: docker-compose.yml
environment:
  type: sandbox
  region: us-west-2
  isolation: standard
services:
  - name: frontend
    type: container
  - name: database
    type: managed_database
network:
  public_ingress: false
  outbound_policy: restricted
  project_isolation: true
resources:
  cpu_limit: 4
  memory_limit: 8192
  storage_limit_gb: 50
lifecycle:
  auto_stop: true
  backup_enabled: true
  retention_days: 30
"""


def test_valid_manifest_passes() -> None:
    parsed = validate_manifest_yaml(VALID_MANIFEST_YAML)
    assert parsed["project"]["id"] == "harborlight"


def test_invalid_manifest_raises() -> None:
    bad_yaml = VALID_MANIFEST_YAML.replace('schema_version: "1.0"', 'schema_version: "2.0"')
    with pytest.raises(jsonschema.ValidationError):
        validate_manifest_yaml(bad_yaml)


def test_lifecycle_valid_transition() -> None:
    validate_transition(EnvironmentState.REQUESTED, EnvironmentState.VALIDATING)
    validate_transition(EnvironmentState.READY, EnvironmentState.TESTING)


def test_lifecycle_invalid_transition_raises() -> None:
    with pytest.raises(InvalidStateTransitionError):
        validate_transition(EnvironmentState.REQUESTED, EnvironmentState.READY)
