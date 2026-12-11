"""CLI entrypoint for the 5-minute scheduled preview reaper with forensic S3 snapshots."""

from __future__ import annotations

import json
import sys

from workers.provisioning.ecs_preview import EcsConfig, EcsPreviewBackend


def main() -> int:
    cfg = EcsConfig.from_env()
    missing = cfg.missing()
    if missing:
        print(json.dumps({"reaped": [], "skipped": f"EcsConfig incomplete: {', '.join(missing)}"}))
        return 0
    import boto3

    s3 = boto3.client("s3", region_name=cfg.region)
    backend = EcsPreviewBackend(cfg, push=False, s3=s3)
    reaped = backend.reap_expired()
    print(json.dumps({"reaped": reaped, "count": len(reaped)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
