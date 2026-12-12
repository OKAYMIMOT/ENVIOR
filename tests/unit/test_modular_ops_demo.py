"""Section 9 tests: Modular Operations Workspace multi-repo real-reuse demonstration."""

from __future__ import annotations

from pathlib import Path

from scripts.build_modular_ops_demo import build_modular_ops_demo


def test_modular_ops_workspace_demo_end_to_end(tmp_path: Path) -> None:
    envior_root = Path(__file__).resolve().parents[2]
    second_repo = tmp_path / "ops_helper_repo"
    second_repo.mkdir()
    (second_repo / "LICENSE").write_text("MIT License", encoding="utf-8")
    (second_repo / "sku_utils.py").write_text(
        "def normalize_sku(s: str) -> str: return s.strip().upper()\n", encoding="utf-8"
    )

    report = build_modular_ops_demo(
        envior_root=envior_root,
        second_repo_root=second_repo,
        second_repo_url="https://github.com/org/ops-helper",
        second_repo_file="sku_utils.py",
        output_root=tmp_path / "demo_out",
    )

    assert len(report["independent_source_repos"]) == 2
    assert report["reused_file_count"] == 2
    assert report["tests_passed"] is True
    assert report["deliverables_complete"] is True
    ws = Path(report["workspace_path"])
    for expected in (
        "REQUIREMENTS.md",
        "ARCHITECTURE.md",
        "assembly.manifest.json",
        "compatibility.report.json",
        "sbom.cdx.json",
        "performance.report.json",
        "KNOWN_LIMITATIONS.md",
        "composition.report.json",
        "migrations/001_init.sql",
    ):
        assert (ws / expected).is_file()
