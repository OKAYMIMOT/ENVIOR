"""Tamper-evident customer handoff evidence bundle (.zip + SHA256SUMS.txt)."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from typing import Any


def create_evidence_bundle(
    project_slug: str,
    sarif: dict[str, Any],
    sbom: dict[str, Any],
    audit_events: list[dict[str, Any]],
    screenshots: dict[str, bytes] | None = None,
    s3: Any = None,
    bucket: str = "envior-artifacts-528965473467",
) -> tuple[bytes, str | None]:
    """Build a `.zip` containing SARIF, SBOM, audit timeline, screenshots, and `SHA256SUMS.txt`."""
    entries: dict[str, bytes] = {
        "security.sarif.json": json.dumps(sarif, indent=2).encode("utf-8"),
        "sbom.cyclonedx.json": json.dumps(sbom, indent=2).encode("utf-8"),
        "audit_events.json": json.dumps(audit_events, indent=2).encode("utf-8"),
    }
    for name, content in (screenshots or {}).items():
        entries[f"screenshots/{name}"] = content

    sums = [f"{hashlib.sha256(data).hexdigest()}  {path}" for path, data in sorted(entries.items())]
    entries["SHA256SUMS.txt"] = ("\n".join(sums) + "\n").encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path, data in sorted(entries.items()):
            zf.writestr(path, data)
    raw = buf.getvalue()

    s3_key: str | None = None
    if s3 is not None and bucket:
        s3_key = f"bundles/{project_slug}/evidence-bundle.zip"
        s3.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=raw,
            ContentType="application/zip",
        )
    return raw, s3_key
