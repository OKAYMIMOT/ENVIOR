"""Phase 1 PR J: Test and runtime intelligence with isolated execution evidence."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from workers.intelligence.snapshot import create_repository_snapshot
from workers.testing.sandbox import IsolatedSandboxRunner, SandboxIsolationError, SandboxPolicy


def detect_runtime_and_tests(repo_path: Path) -> dict[str, Any]:
    """Discover test frameworks, build commands, and runtime requirements."""
    root = repo_path.resolve()
    test_frameworks: list[str] = []
    build_commands: list[str] = []
    runtime_requirements: list[str] = []
    test_files: list[str] = []

    for p in sorted(root.rglob("*")):
        if not p.is_file() or any(
            part in {".git", ".venv", "node_modules", "__pycache__"} for part in p.parts
        ):
            continue
        rel = p.relative_to(root).as_posix()
        name = p.name
        if (name.startswith("test_") and p.suffix == ".py") or name.endswith(
            ("_test.py", ".test.ts", ".spec.ts", ".test.js", ".spec.js")
        ):
            test_files.append(rel)

    if (root / "pyproject.toml").is_file() or any(f.endswith(".py") for f in test_files):
        runtime_requirements.append("python")
        test_frameworks.append("pytest")
        build_commands.append("pytest -q")

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        runtime_requirements.append("node")
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            scripts = data.get("scripts", {})
            if isinstance(scripts, dict):
                if "build" in scripts:
                    build_commands.append("npm run build")
                if "test" in scripts:
                    test_frameworks.append("npm-test")
                    build_commands.append("npm test")
        except json.JSONDecodeError:
            pass

    if (root / "Dockerfile").is_file():
        runtime_requirements.append("docker")
        build_commands.append("docker build .")

    return {
        "test_frameworks": sorted(set(test_frameworks)),
        "build_commands": build_commands,
        "runtime_requirements": sorted(set(runtime_requirements)),
        "discovered_test_files": test_files,
        "tests_discovered_count": len(test_files),
    }


def evaluate_runtime_intelligence(
    repo_path: Path,
    *,
    commit_sha: str | None = None,
    execute_tests: bool = False,
    policy: SandboxPolicy | None = None,
) -> dict[str, Any]:
    """Discover tests/runtime and optionally run safe tests inside an isolated sandbox."""
    snapshot = create_repository_snapshot(repo_path, commit_sha=commit_sha)
    discovered = detect_runtime_and_tests(repo_path)

    tests_executed = False
    tests_passed = False
    unrun_reason: str | None = None
    execution_record: dict[str, Any] | None = None

    if not discovered["discovered_test_files"]:
        unrun_reason = "no_tests_discovered"
    elif not execute_tests:
        unrun_reason = "execution_not_requested"
    elif "pytest" in discovered["test_frameworks"]:
        runner = IsolatedSandboxRunner(
            policy
            or SandboxPolicy(
                timeout_seconds=60,
                allow_network=False,
                backend="subprocess_restricted",
            )
        )
        try:
            res = runner.run_pytest(repo_path)
            tests_executed = True
            tests_passed = res.passed
            execution_record = res.to_dict()
        except SandboxIsolationError as exc:
            unrun_reason = f"sandbox_isolation_error: {exc}"
    else:
        unrun_reason = "unsupported_test_runner_in_sandbox"

    if tests_executed and tests_passed:
        maturity_score = "L3"
    elif discovered["tests_discovered_count"] > 0:
        maturity_score = "L2"
    else:
        maturity_score = "L1"

    return {
        "snapshot_id": snapshot.snapshot_id,
        "commit_sha": snapshot.commit_sha,
        "python_executable": sys.executable,
        "discovery": discovered,
        "tests_discovered": discovered["tests_discovered_count"],
        "tests_executed": tests_executed,
        "tests_passed": tests_passed,
        "unrun_reason": unrun_reason,
        "maturity_score": maturity_score,
        "execution": execution_record,
    }
