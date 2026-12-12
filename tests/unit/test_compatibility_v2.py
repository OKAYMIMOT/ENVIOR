"""Phase 3 PR O tests: 15-dimension Compatibility Engine v2."""

from __future__ import annotations

from workers.intelligence.compatibility_v2 import evaluate_compatibility_v2


def test_language_match_alone_cannot_establish_compatible() -> None:
    res = evaluate_compatibility_v2(
        target_stack={"language": "python"},
        capability={"languages": ["python"]},
    )
    assert res["outcome"] == "unknown"
    assert "runtime" in res["unknown_dimensions"]
    assert "license" in res["unknown_dimensions"]


def test_common_incompatibilities_and_adaptations() -> None:
    # Migration collision + AGPL + airgapped network violation -> incompatible
    bad = evaluate_compatibility_v2(
        target_stack={
            "language": "python",
            "runtime": "python3.12",
            "existing_tables": ["users"],
            "airgapped": True,
        },
        capability={
            "languages": ["python"],
            "runtime": "python3.12",
            "tables": ["users"],
            "requires_outbound_network": True,
            "license": "AGPL-3.0",
        },
    )
    assert bad["outcome"] == "incompatible"
    assert len(bad["incompatibilities"]) == 3

    # Compatible with adaptation (sqlite -> postgres)
    adapt = evaluate_compatibility_v2(
        target_stack={"language": "python", "runtime": "python3.12", "database": "postgres"},
        capability={
            "languages": ["python"],
            "runtime": "python3.12",
            "database": "sqlite",
            "license": "MIT",
        },
    )
    assert adapt["outcome"] == "compatible_with_adaptation"
    assert "db-adapter:sqlite-to-postgres" in adapt["adaptations_required"]
