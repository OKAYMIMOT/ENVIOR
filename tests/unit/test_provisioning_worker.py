"""Unit tests for CloudAdapter and idempotent ProvisioningRunner."""

from packages.cloud_adapters import ProvisioningOutput
from workers.provisioning import ProvisioningJobRequest, ProvisioningRunner


class _FakeCloudAdapter:
    def __init__(self) -> None:
        self.calls = 0

    def provision_environment(
        self,
        *,
        environment_id: str,
        project_id: str,
        region: str,
        isolation: str,
    ) -> ProvisioningOutput:
        self.calls += 1
        return ProvisioningOutput(
            environment_id=environment_id,
            status="READY",
            outputs={"project_id": project_id, "region": region, "isolation": isolation},
        )

    def destroy_environment(self, *, environment_id: str) -> ProvisioningOutput:
        return ProvisioningOutput(environment_id=environment_id, status="DESTROYED")


def test_provisioning_runner_is_idempotent() -> None:
    adapter = _FakeCloudAdapter()
    runner = ProvisioningRunner(adapter)
    job = ProvisioningJobRequest(
        idempotency_key="req-001",
        environment_id="env-123",
        project_id="harborlight",
    )

    first = runner.run(job)
    second = runner.run(job)

    assert first == second
    assert first.status == "READY"
    assert adapter.calls == 1
