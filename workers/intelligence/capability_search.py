"""Phase 2 PR N: Deterministic, explainable capability discovery & search."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.lower()) if len(t) >= 2}


def search_capabilities(
    capabilities: list[dict[str, Any]],
    *,
    query: str = "",
    language: str | None = None,
    framework: str | None = None,
    capability_type: str | None = None,
    interface: str | None = None,
    dependency: str | None = None,
    workflow: str | None = None,
    license_id: str | None = None,
    model_ranker: Callable[[str, list[dict[str, Any]]], dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Deterministically filter, rank, and explain capability candidates with source evidence."""
    q_tokens = _tokens(query)
    selected: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for cap in capabilities:
        name = str(cap.get("name", "unnamed"))
        reasons_reject: list[str] = []
        reasons_match: list[str] = []
        score = 0.0

        langs = {str(x).lower() for x in cap.get("languages", [])}
        frameworks = {str(x).lower() for x in cap.get("frameworks", [])}
        level = str(cap.get("level", "")).lower()
        deps = {str(x).lower() for x in cap.get("dependency_closure", [])}
        workflows = {str(x).lower() for x in cap.get("workflows", [])}
        cap_license = str(cap.get("license", "unknown"))
        interfaces_text = " ".join(str(i) for i in cap.get("interfaces", [])).lower()

        if language and language.lower() not in langs:
            reasons_reject.append(f"language mismatch: requires '{language}'")
        elif language:
            score += 3.0
            reasons_match.append(f"matches language '{language}'")

        if framework and framework.lower() not in frameworks:
            reasons_reject.append(f"framework mismatch: requires '{framework}'")
        elif framework:
            score += 3.0
            reasons_match.append(f"matches framework '{framework}'")

        if capability_type and capability_type.lower() != level:
            reasons_reject.append(f"type mismatch: expected '{capability_type}', got '{level}'")
        elif capability_type:
            score += 2.0
            reasons_match.append(f"matches capability_type '{capability_type}'")

        if interface and interface.lower() not in interfaces_text:
            reasons_reject.append(f"interface mismatch: '{interface}' not found")
        elif interface:
            score += 3.0
            reasons_match.append(f"exposes interface matching '{interface}'")

        if dependency and dependency.lower() not in deps:
            reasons_reject.append(f"dependency mismatch: '{dependency}' not in closure")
        elif dependency:
            score += 2.0
            reasons_match.append(f"uses dependency '{dependency}'")

        if workflow and workflow.lower() not in workflows:
            reasons_reject.append(f"workflow mismatch: '{workflow}' not supported")
        elif workflow:
            score += 2.5
            reasons_match.append(f"supports workflow '{workflow}'")

        if license_id and license_id.lower() != cap_license.lower():
            reasons_reject.append(f"license mismatch: expected '{license_id}', got '{cap_license}'")
        elif license_id:
            score += 2.0
            reasons_match.append(f"matches license '{license_id}'")

        if q_tokens:
            corpus = _tokens(
                " ".join(
                    [
                        name,
                        str(cap.get("summary", "")),
                        " ".join(langs),
                        " ".join(frameworks),
                        interfaces_text,
                        " ".join(workflows),
                    ]
                )
            )
            overlap = sorted(q_tokens & corpus)
            if not overlap:
                reasons_reject.append("no lexical match for natural-language query")
            else:
                score += float(len(overlap)) * 1.5
                reasons_match.append(f"query terms matched: {', '.join(overlap)}")

        evidence = {
            "source_paths": cap.get("source_paths", []),
            "provenance": cap.get("provenance", {}),
        }

        if reasons_reject:
            rejected.append(
                {
                    "name": name,
                    "rejection_reasons": reasons_reject,
                    "source_evidence": evidence,
                }
            )
        else:
            selected.append(
                {
                    "name": name,
                    "score": round(score, 2),
                    "matched_reasons": reasons_match or ["matched default filter"],
                    "source_evidence": evidence,
                    "capability": cap,
                }
            )

    if model_ranker is not None and selected:
        boosts = model_ranker(query, [item["capability"] for item in selected])
        for item in selected:
            boost = float(boosts.get(item["name"], 0.0))
            if boost:
                item["score"] = round(item["score"] + boost, 2)
                item["matched_reasons"].append(f"model_ranker_boost: {boost:+.2f}")

    selected.sort(key=lambda x: (-x["score"], x["name"]))
    return {
        "query": query,
        "selected": selected,
        "rejected": rejected,
    }
