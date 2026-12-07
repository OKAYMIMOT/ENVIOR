"""Idempotent provisioning job runner using CloudAdapter."""

from __future__ import annotations

from dataclasses import dataclass

from packages.cloud_adapters import CloudAdapter, ProvisioningOutput


@dataclass(frozen=True)
class ProvisioningJobRequest:
    """Normalized provisioning job payload."""

    idempotency_key: str
    environment_id: str
    project_id: str
    region: str = "us-west-2"
    isolation: str = "standard"


class ProvisioningRunner:
    """Executes provisioning jobs with idempotency deduplication."""

    def __init__(self, adapter: CloudAdapter) -> None:
        self._adapter = adapter
        self._completed: dict[str, ProvisioningOutput] = {}

    def run(self, job: ProvisioningJobRequest) -> ProvisioningOutput:
        """Run a provisioning job, returning cached output for duplicate keys."""
        if job.idempotency_key in self._completed:
            return self._completed[job.idempotency_key]
        result = self._adapter.provision_environment(
            environment_id=job.environment_id,
            project_id=job.project_id,
            region=job.region,
            isolation=job.isolation,
        )
        self._completed[job.idempotency_key] = result
        return result
