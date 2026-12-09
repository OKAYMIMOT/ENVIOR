"""OpenTofu-backed CloudAdapter implementation."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from packages.cloud_adapters.base import CloudAdapter, ProvisioningOutput


class OpenTofuCloudAdapter(CloudAdapter):
    """Executes OpenTofu CLI commands against a working directory."""

    def __init__(self, workdir: str | Path, dry_run: bool = True) -> None:
        self.workdir = str(workdir)
        self.dry_run = dry_run

    def _run(self, args: list[str], env_vars: dict[str, str] | None = None) -> str:
        if self.dry_run:
            return ""
        env = os.environ.copy()
        if env_vars:
            env.update(env_vars)
        result = subprocess.run(
            ["tofu", *args],
            cwd=self.workdir,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout

    def provision(self, environment_id: str, manifest: dict[str, object]) -> ProvisioningOutput:
        """Initialize, select workspace, and apply OpenTofu configuration for an environment."""
        region = str(manifest.get("region", "us-west-2"))
        tf_vars = {
            "TF_VAR_environment_id": environment_id,
            "TF_VAR_region": region,
        }
        self._run(["init", "-input=false"], tf_vars)
        self._run(["workspace", "select", "-or-create", environment_id], tf_vars)
        self._run(["apply", "-auto-approve", "-input=false"], tf_vars)

        outputs: dict[str, str] = {"region": region, "workspace": environment_id}
        if not self.dry_run:
            raw_out = self._run(["output", "-json"], tf_vars)
            if raw_out.strip():
                parsed = json.loads(raw_out)
                for key, val in parsed.items():
                    if isinstance(val, dict) and "value" in val:
                        outputs[key] = str(val["value"])

        return ProvisioningOutput(
            environment_id=environment_id,
            status="PROVISIONED",
            outputs=outputs,
        )

    def destroy(self, environment_id: str) -> None:
        """Destroy OpenTofu-managed resources for an environment."""
        self._run(["init", "-input=false"])
        self._run(["workspace", "select", "-or-create", environment_id])
        self._run(["destroy", "-auto-approve", "-input=false"])
