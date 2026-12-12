"""Phase 3 PR R: Planner v2 — catalog-backed, compatibility-checked, dependency-aware planning."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from workers.foundry.assembler import validate_project_name
from workers.foundry.intake import parse_requirements
from workers.intelligence.capability_search import search_capabilities
from workers.intelligence.compatibility_v2 import evaluate_compatibility_v2


def build_implementation_plan_v2(
    *,
    project_name: str,
    prompt: str,
    target_stack: dict[str, Any],
    catalog: list[dict[str, Any]],
) -> dict[str, Any]:
    """Retrieve candidates from catalog, evaluate compatibility, and emit an explainable plan.

    Selecting a capability never automatically marks a requirement complete; every
    requirement tracks `status = 'candidate_selected_pending_verification'` or
    `'new_development_required'`.
    """
    safe_name = validate_project_name(project_name)
    spec = parse_requirements(safe_name, prompt)
    entities: list[str] = list(spec.get("entities", [])) or ["Core"]

    selected_candidates: list[dict[str, Any]] = []
    rejected_candidates: list[dict[str, Any]] = []
    required_adaptations: list[str] = []
    requirement_coverage: list[dict[str, Any]] = []
    missing_functionality: list[str] = []

    for entity in entities:
        search_res = search_capabilities(
            catalog,
            query=f"{entity} {prompt}",
            language=str(target_stack.get("language", "")) or None,
        )
        matched_for_entity = False
        for hit in search_res["selected"]:
            cap = hit["capability"]
            compat = evaluate_compatibility_v2(target_stack=target_stack, capability=cap)
            if compat["outcome"] in {"compatible", "compatible_with_adaptation"}:
                selected_candidates.append(
                    {
                        "requirement": entity,
                        "capability_name": cap["name"],
                        "compatibility": compat["outcome"],
                        "adaptations_required": compat["adaptations_required"],
                        "matched_reasons": hit["matched_reasons"],
                        "source_evidence": hit["source_evidence"],
                    }
                )
                required_adaptations.extend(compat["adaptations_required"])
                requirement_coverage.append(
                    {
                        "requirement": entity,
                        "strategy": "reuse_with_adaptation"
                        if compat["adaptations_required"]
                        else "reuse",
                        "candidate": cap["name"],
                        "status": "candidate_selected_pending_verification",
                    }
                )
                matched_for_entity = True
                break
            rejected_candidates.append(
                {
                    "requirement": entity,
                    "capability_name": cap["name"],
                    "reason": f"compatibility={compat['outcome']}",
                    "incompatibilities": compat["incompatibilities"],
                }
            )

        if not matched_for_entity:
            missing_functionality.append(entity)
            requirement_coverage.append(
                {
                    "requirement": entity,
                    "strategy": "new_development",
                    "candidate": None,
                    "status": "new_development_required",
                }
            )

    adapt_count = len(set(required_adaptations))
    missing_count = len(missing_functionality)
    if missing_count >= 3 or adapt_count >= 3:
        complexity = "high"
    elif missing_count >= 1 or adapt_count >= 1:
        complexity = "medium"
    else:
        complexity = "low"

    return {
        "schema_version": "2.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "project_name": safe_name,
        "requirements_spec": spec,
        "target_stack": target_stack,
        "selected_candidates": selected_candidates,
        "rejected_candidates": rejected_candidates,
        "requirement_coverage": requirement_coverage,
        "missing_functionality": missing_functionality,
        "required_adaptations": sorted(set(required_adaptations)),
        "integration_complexity": complexity,
        "approval_checkpoints": [
            {
                "stage": "plan_review",
                "required": True,
                "reason": "Approve reuse vs new-development decisions before assembly.",
            },
            {
                "stage": "post_integration_verification",
                "required": True,
                "reason": "Verify isolated integration tests and security gates before promotion.",
            },
        ],
    }
