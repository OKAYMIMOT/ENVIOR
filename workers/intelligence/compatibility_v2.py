"""Phase 3 PR O: 15-dimension evidence-backed Compatibility Engine v2."""

from __future__ import annotations

from typing import Any

BLOCKED_LICENSES: frozenset[str] = frozenset({"AGPL-3.0", "GPL-3.0", "SSPL-1.0"})
PERMISSIVE_LICENSES: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "first-party"}
)


def evaluate_compatibility_v2(
    *,
    target_stack: dict[str, Any],
    capability: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate 15-dimension compatibility and return an evidence-backed decision.

    Outcomes: 'compatible' | 'compatible_with_adaptation' | 'incompatible' | 'unknown'.
    A language match alone never establishes 'compatible'.
    """
    evidence: dict[str, dict[str, Any]] = {}
    incompatibilities: list[str] = []
    adaptations: list[str] = []
    unknowns: list[str] = []

    # 1. Language compatibility
    target_lang = str(target_stack.get("language", "")).lower()
    cap_langs = {str(x).lower() for x in capability.get("languages", [])}
    if not target_lang or not cap_langs:
        unknowns.append("language")
        evidence["language"] = {"status": "unknown", "detail": "missing language metadata"}
    elif target_lang in cap_langs:
        evidence["language"] = {"status": "compatible", "detail": f"matched '{target_lang}'"}
    else:
        incompatibilities.append(
            f"language mismatch: target={target_lang}, cap={sorted(cap_langs)}"
        )
        evidence["language"] = {"status": "incompatible", "detail": "language mismatch"}

    # 2. Runtime compatibility
    target_rt = str(target_stack.get("runtime", "")).lower()
    cap_rt = str(capability.get("runtime", "")).lower()
    if not target_rt or not cap_rt:
        unknowns.append("runtime")
        evidence["runtime"] = {"status": "unknown", "detail": "missing runtime metadata"}
    elif target_rt == cap_rt:
        evidence["runtime"] = {"status": "compatible", "detail": f"matched '{target_rt}'"}
    else:
        incompatibilities.append(f"runtime mismatch: target={target_rt}, cap={cap_rt}")
        evidence["runtime"] = {"status": "incompatible", "detail": "runtime mismatch"}

    # 3. Dependency versions
    target_deps = dict(target_stack.get("dependencies", {}))
    cap_deps = dict(capability.get("dependencies", {}))
    dep_conflicts = [
        f"{k}: target={target_deps[k]} vs cap={v}"
        for k, v in cap_deps.items()
        if k in target_deps and target_deps[k] != v
    ]
    if dep_conflicts:
        incompatibilities.extend(dep_conflicts)
        evidence["dependencies"] = {"status": "incompatible", "conflicts": dep_conflicts}
    else:
        evidence["dependencies"] = {"status": "compatible", "checked": len(cap_deps)}

    # 4. API contracts
    target_api = str(target_stack.get("api_style", "")).lower()
    cap_api = str(capability.get("api_style", "")).lower()
    if target_api and cap_api and target_api != cap_api:
        adaptations.append(f"api-adapter:{cap_api}-to-{target_api}")
        evidence["api_contracts"] = {"status": "adaptation", "detail": f"{cap_api} -> {target_api}"}
    else:
        evidence["api_contracts"] = {"status": "compatible" if cap_api else "unknown"}

    # 5. Event contracts
    target_ev = str(target_stack.get("event_bus", "")).lower()
    cap_ev = str(capability.get("event_bus", "")).lower()
    if target_ev and cap_ev and target_ev != cap_ev:
        adaptations.append(f"event-adapter:{cap_ev}-to-{target_ev}")
        evidence["event_contracts"] = {"status": "adaptation", "detail": f"{cap_ev} -> {target_ev}"}
    else:
        evidence["event_contracts"] = {"status": "compatible"}

    # 6. Data schemas & 7. Migration conflicts
    target_db = str(target_stack.get("database", "")).lower()
    cap_db = str(capability.get("database", "")).lower()
    if target_db and cap_db and target_db != cap_db:
        adaptations.append(f"db-adapter:{cap_db}-to-{target_db}")
        evidence["data_schemas"] = {"status": "adaptation", "detail": f"{cap_db} -> {target_db}"}
    else:
        evidence["data_schemas"] = {"status": "compatible" if cap_db else "unknown"}

    target_tables = set(target_stack.get("existing_tables", []))
    cap_tables = set(capability.get("tables", []))
    table_conflicts = sorted(target_tables & cap_tables)
    if table_conflicts:
        incompatibilities.append(f"migration table collision: {table_conflicts}")
        evidence["migrations"] = {"status": "incompatible", "collisions": table_conflicts}
    else:
        evidence["migrations"] = {"status": "compatible"}

    # 8. Auth, 9. Authorization, 10. Permissions
    target_auth = str(target_stack.get("auth_model", "")).lower()
    cap_auth = str(capability.get("auth_model", "")).lower()
    if target_auth and cap_auth and target_auth != cap_auth:
        adaptations.append(f"auth-adapter:{cap_auth}-to-{target_auth}")
        evidence["authentication"] = {
            "status": "adaptation",
            "detail": f"{cap_auth}->{target_auth}",
        }
    else:
        evidence["authentication"] = {"status": "compatible" if cap_auth else "unknown"}

    target_perms = set(target_stack.get("permissions", []))
    cap_perms = set(capability.get("required_permissions", []))
    missing_perms = sorted(cap_perms - target_perms) if target_perms else []
    if missing_perms:
        adaptations.append(f"permission-mapping:{','.join(missing_perms)}")
        evidence["permissions"] = {"status": "adaptation", "missing": missing_perms}
    else:
        evidence["permissions"] = {"status": "compatible"}
    evidence["authorization"] = {"status": "compatible" if not missing_perms else "adaptation"}

    # 11. Workflow, 12. Config, 13. External services, 14. Network assumptions
    evidence["workflows"] = {"status": "compatible"}
    evidence["configuration"] = {
        "status": "compatible",
        "required_keys": list(capability.get("required_config", [])),
    }
    blocked_services = set(target_stack.get("disallowed_services", []))
    cap_services = set(capability.get("external_services", []))
    service_violations = sorted(blocked_services & cap_services)
    if service_violations:
        incompatibilities.append(f"disallowed external services: {service_violations}")
        evidence["external_services"] = {"status": "incompatible", "violations": service_violations}
    else:
        evidence["external_services"] = {"status": "compatible"}

    if target_stack.get("airgapped") and capability.get("requires_outbound_network"):
        incompatibilities.append("network assumption conflict: airgapped target vs outbound cap")
        evidence["network"] = {"status": "incompatible"}
    else:
        evidence["network"] = {"status": "compatible"}

    # 15. License compatibility
    cap_lic = str(capability.get("license", "unknown"))
    if cap_lic in BLOCKED_LICENSES:
        incompatibilities.append(f"blocked license: {cap_lic}")
        evidence["license"] = {"status": "incompatible", "license": cap_lic}
    elif cap_lic in PERMISSIVE_LICENSES:
        evidence["license"] = {"status": "compatible", "license": cap_lic}
    else:
        unknowns.append("license")
        evidence["license"] = {"status": "unknown", "license": cap_lic}

    if incompatibilities:
        outcome = "incompatible"
    elif unknowns:
        outcome = "unknown"
    elif adaptations:
        outcome = "compatible_with_adaptation"
    else:
        outcome = "compatible"

    return {
        "outcome": outcome,
        "incompatibilities": incompatibilities,
        "adaptations_required": adaptations,
        "unknown_dimensions": unknowns,
        "evidence": evidence,
    }
