"""Section 15: Gap-driven OSS repository recommender based on catalog coverage & license gaps."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from workers.intelligence.quality_scoring import BLOCKED_LICENSES, PERMISSIVE_LICENSES

CURATED_PERMISSIVE_CANDIDATES: list[dict[str, Any]] = [
    {
        "repo": "docusealco/docuseal",
        "domain": "document_management",
        "license": "MIT",
        "languages": ["ruby", "typescript"],
        "reason": "Permissive document intake/signing alternative to AGPL paperless-ngx",
    },
    {
        "repo": "apache/tika",
        "domain": "document_management",
        "license": "Apache-2.0",
        "languages": ["java"],
        "reason": "Permissive document parsing & OCR extraction engine",
    },
    {
        "repo": "taigaio/taiga-back",
        "domain": "project_management",
        "license": "MPL-2.0",
        "languages": ["python"],
        "reason": "Python project/sprint management reference",
    },
    {
        "repo": "focalboard/focalboard",
        "domain": "project_management",
        "license": "MIT",
        "languages": ["go", "typescript"],
        "reason": "Permissive MIT project/task/board alternative to AGPL plane",
    },
    {
        "repo": "inventree/InvenTree",
        "domain": "inventory_erp",
        "license": "MIT",
        "languages": ["python"],
        "reason": "Permissive MIT Python inventory/stock alternative to AGPL erpnext",
    },
]

_REPO_DOMAIN_MAP: dict[str, str] = {
    "paperless-ngx": "document_management",
    "chatwoot": "communication_inbox",
    "plane": "project_management",
    "appsmith": "configurable_ui",
    "superset": "analytics",
    "erpnext": "inventory_erp",
}


def recommend_next_repositories(
    ingestion_root: Path,
    *,
    candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Analyze ingested repos for copyleft/missing domain gaps and recommend permissive targets."""
    domain_status: dict[str, dict[str, str]] = {}
    if ingestion_root.is_dir():
        for snap_file in sorted(ingestion_root.glob("*/snapshot.json")):
            slug = snap_file.parent.name
            data = json.loads(snap_file.read_text(encoding="utf-8"))
            lics = data.get("licenses", [])
            primary_lic = str(lics[0]["spdx_id"]) if lics else "unknown"
            domain = _REPO_DOMAIN_MAP.get(slug, slug)
            domain_status[domain] = {
                "repo_slug": slug,
                "license": primary_lic,
                "reuse_eligible": "yes" if primary_lic in PERMISSIVE_LICENSES else "no",
            }

    gap_domains = sorted(
        d
        for d, info in domain_status.items()
        if info["license"] in BLOCKED_LICENSES or info["reuse_eligible"] == "no"
    )

    pool = candidates if candidates is not None else CURATED_PERMISSIVE_CANDIDATES
    recommendations: list[dict[str, Any]] = []
    for cand in pool:
        lic = str(cand.get("license", "unknown"))
        if lic not in PERMISSIVE_LICENSES:
            continue
        domain = str(cand.get("domain", ""))
        fills_gap = domain in gap_domains
        score = 10.0 if fills_gap else 5.0
        recommendations.append(
            {
                "repo": cand["repo"],
                "domain": domain,
                "license": lic,
                "languages": cand.get("languages", []),
                "fills_license_or_coverage_gap": fills_gap,
                "priority_score": score,
                "reason": cand.get("reason", ""),
            }
        )

    recommendations.sort(key=lambda r: (-r["priority_score"], r["repo"]))
    return {
        "analyzed_domains": domain_status,
        "gap_domains": gap_domains,
        "recommendations": recommendations,
    }
