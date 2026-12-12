"""Tests for Automated Capability Extraction and Safe Path-Bounded AI Patching."""

from __future__ import annotations

from pathlib import Path

import pytest

from workers.foundry.assembler import apply_fenced_file_patches, make_gateway_repair_fn
from workers.intelligence.extractor import extract_capabilities_from_dna
from workers.intelligence.model_gateway import ModelGateway


def test_extract_capabilities_from_dna() -> None:
    dna = {
        "identity": {
            "name": "envior",
            "source_url": "https://github.com/OKAYMIMOT/envior",
            "commit_sha": "abc123",
            "license": "MIT",
        },
        "technology": {"languages": ["Python"]},
        "interfaces": {"routes": [{"path": "/health", "evidence": "main.py:10"}]},
        "data": {"models": [{"name": "Project", "evidence": "models.py:5"}]},
        "deployment": {"container_files": ["Dockerfile"]},
    }
    caps = extract_capabilities_from_dna(dna)
    levels = {c["level"] for c in caps}
    assert levels == {"subsystem", "component", "blueprint"}
    assert all(c["source_commit"] == "abc123" for c in caps)


def test_apply_fenced_file_patches_and_block_traversal(tmp_path: Path) -> None:
    good_out = "FILE: tests/test_fix.py\n```python\ndef test_ok():\n    assert True\n```\n"
    patched = apply_fenced_file_patches(tmp_path, good_out)
    assert patched == ["tests/test_fix.py"]
    assert "assert True" in (tmp_path / "tests" / "test_fix.py").read_text(encoding="utf-8")

    gw = ModelGateway(remote_provider=lambda _p: good_out)
    make_gateway_repair_fn(tmp_path, gw)(1, "failure")
    assert (tmp_path / "repair_attempt_1.md").is_file()

    bad_out = "FILE: ../escape.py\n```python\nprint('pwn')\n```\n"
    with pytest.raises(ValueError):
        apply_fenced_file_patches(tmp_path, bad_out)
