"""1-Click Customer Shadow Twin: convert sanitized docker-compose into an isolated ENVIOR manifest."""

from __future__ import annotations

from typing import Any

import yaml

from workers.provisioning.builder import slugify


def import_compose_to_manifest(project_name: str, compose_yaml: str) -> dict[str, Any]:
    """Parse a `docker-compose.yml` string and generate an air-gapped ENVIOR manifest v1.0."""
    parsed = yaml.safe_load(compose_yaml) or {}
    raw_services = parsed.get("services", {}) if isinstance(parsed, dict) else {}
    services = [{"name": str(name), "type": "container"} for name in raw_services] or [
        {"name": "app", "type": "container"}
    ]

    first_svc = next(iter(raw_services.values()), {}) if raw_services else {}
    port = 8000
    ports = first_svc.get("ports", []) if isinstance(first_svc, dict) else []
    if ports:
        raw_port = str(ports[0]).split(":")[-1].split("/")[0]
        if raw_port.isdigit():
            port = int(raw_port)

    return {
        "schema_version": "1.0",
        "project": {
            "id": slugify(project_name),
            "name": project_name,
            "owner_team": "fde-shadow-twin",
        },
        "runtime": {
            "provider": "aws",
            "orchestrator": "ecs",
            "deployment_file": "docker-compose.yml",
        },
        "environment": {"type": "sandbox", "region": "us-west-2", "isolation": "strict"},
        "services": services,
        "network": {"public_ingress": False, "outbound_policy": "deny", "project_isolation": True},
        "resources": {"cpu_limit": 1, "memory_limit": 512, "storage_limit_gb": 2},
        "lifecycle": {"auto_stop": True, "backup_enabled": False, "retention_days": 1},
        "build": {
            "template": "web-application",
            "stack": "static",
            "port": port,
            "health_check_path": "/health",
            "preview_ttl_minutes": 60,
        },
    }
