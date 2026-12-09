"""Abstract interfaces for cloud providers and container orchestrators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class ProvisioningOutput:
    """Normalized output returned by a cloud or orchestrator adapter."""

    environment_id: str
    status: str
    outputs: dict[str, str] = field(default_factory=dict)


class CloudAdapter(Protocol):
    """Provider-independent interface for cloud infrastructure provisioning."""

    def provision_environment(
        self,
        *,
        environment_id: str,
        project_id: str,
        region: str,
        isolation: str,
    ) -> ProvisioningOutput:
        """Provision isolated cloud resources for an environment."""

    def destroy_environment(self, *, environment_id: str) -> ProvisioningOutput:
        """Tear down all cloud resources for an environment."""


class OrchestratorAdapter(Protocol):
    """Provider-independent interface for container orchestration (ECS, Kubernetes, etc.)."""

    def deploy_services(self, *, environment_id: str, deployment_file: str) -> ProvisioningOutput:
        """Deploy application services into the provisioned environment."""
