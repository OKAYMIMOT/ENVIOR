"""OpenTofu-backed CloudAdapter implementation."""

from __future__ import annotations

import subprocess
from pathlib import Path

from packages.cloud_adapters.base import CloudAdapter, ProvisioningOutput


class OpenTofuCloudAdapter(CloudAdapter):
    """Executes OpenTofu CLI commands against a working directory."""

    def __init__(self, workdir: str | Path, dry_run: bool = True) -> None:
        self.workdir = str(workdir)
        self.dry_run = dry_run

    def _run(self, args: list[str]) -> None:
        if self.dry_run:
            return
        subprocess.run(["tofu", *args], cwd=self.workdir, check=True)

    def provision(self, environment_id: str, manifest: dict[str, object]) -> ProvisioningOutput:
        """Initialize and apply OpenTofu configuration for an environment."""
        self._run(["init", "-input=false"])
        self._run(["apply", "-auto-approve", "-input=false"])
        return ProvisioningOutput(
            environment_id=environment_id,
            status="PROVISIONED",
            outputs={"region": str(manifest.get("region", "us-west-2"))},
        )

    def destroy(self, environment_id: str) -> None:
        """Destroy OpenTofu-managed resources for an environment."""
        self._run(["destroy", "-auto-approve", "-input=false"])
