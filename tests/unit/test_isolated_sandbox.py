"""Phase 0 PR B tests: fail-closed isolated execution environments."""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

import pytest

from workers.testing.integration_harness import run_integration_harness
from workers.testing.sandbox import (
    IsolatedSandboxRunner,
    SandboxIsolationError,
    SandboxPolicy,
)


def test_sandbox_strips_control_plane_secrets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENVIOR_JWT_SECRET", "top-secret-jwt")
    monkeypatch.setenv("ENVIOR_API_TOKEN", "top-secret-token")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "aws-secret")
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@host/db")

    (tmp_path / "test_secrets.py").write_text(
        "import os\n"
        "def test_no_control_plane_secrets():\n"
        "    keys = ('ENVIOR_JWT_SECRET', 'ENVIOR_API_TOKEN',\n"
        "            'AWS_SECRET_ACCESS_KEY', 'DATABASE_URL')\n"
        "    for key in keys:\n"
        "        assert key not in os.environ\n",
        encoding="utf-8",
    )

    runner = IsolatedSandboxRunner(SandboxPolicy(backend="subprocess_restricted"))
    res = runner.run_pytest(tmp_path)
    assert res.passed is True
    assert res.cleaned_up is True
    assert res.backend == "subprocess_restricted"
    assert res.command[:3] == [sys.executable, "-m", "pytest"]


def test_sandbox_uses_disposable_workspace_and_cleans_up(tmp_path: Path) -> None:
    (tmp_path / "test_write.py").write_text(
        "from pathlib import Path\n"
        "def test_write_stays_disposable():\n"
        "    Path('ephemeral.txt').write_text('temp')\n"
        "    assert Path('ephemeral.txt').exists()\n",
        encoding="utf-8",
    )

    runner = IsolatedSandboxRunner(SandboxPolicy(backend="subprocess_restricted"))
    res = runner.run_pytest(tmp_path)
    assert res.passed is True
    assert res.cleaned_up is True
    # Original workspace must not be mutated by sandbox execution
    assert not (tmp_path / "ephemeral.txt").exists()


def test_sandbox_blocks_network_by_default(tmp_path: Path) -> None:
    (tmp_path / "test_net.py").write_text(
        "import socket\n"
        "import pytest\n"
        "def test_network_blocked():\n"
        "    with pytest.raises(PermissionError, match='Network|network'):\n"
        "        socket.create_connection(('1.1.1.1', 80), timeout=1)\n",
        encoding="utf-8",
    )

    runner = IsolatedSandboxRunner(
        SandboxPolicy(backend="subprocess_restricted", allow_network=False)
    )
    res = runner.run_pytest(tmp_path)
    assert res.passed is True
    assert res.network_allowed is False


def test_sandbox_timeout_and_cancellation_cleanup(tmp_path: Path) -> None:
    # Timeout test
    runner = IsolatedSandboxRunner(
        SandboxPolicy(backend="subprocess_restricted", timeout_seconds=1)
    )
    res_timeout = runner.run_command(
        tmp_path, [sys.executable, "-c", "import time; time.sleep(10)"]
    )
    assert res_timeout.timed_out is True
    assert res_timeout.passed is False
    assert res_timeout.cleaned_up is True

    # Cancellation test
    cancel = threading.Event()
    timer = threading.Timer(0.2, cancel.set)
    timer.start()
    try:
        res_cancel = runner.run_command(
            tmp_path,
            [sys.executable, "-c", "import time; time.sleep(10)"],
            cancel_event=cancel,
        )
    finally:
        timer.cancel()
    assert res_cancel.cancelled is True
    assert res_cancel.passed is False
    assert res_cancel.cleaned_up is True


def test_sandbox_fails_closed_when_container_isolation_required(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("workers.testing.sandbox._docker_available", lambda: False)
    runner = IsolatedSandboxRunner(SandboxPolicy(require_container_isolation=True))
    with pytest.raises(SandboxIsolationError, match="Refusing to fall back"):
        runner.run_command(tmp_path, [sys.executable, "-c", "print(1)"])


def test_sandbox_rejects_symlink_workspace_escape(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        os.symlink(outside, ws / "escape", target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this Windows host")

    runner = IsolatedSandboxRunner(SandboxPolicy(backend="subprocess_restricted"))
    with pytest.raises(SandboxIsolationError, match="symlink"):
        runner.run_pytest(ws)


def test_integration_harness_records_sandbox_execution(tmp_path: Path) -> None:
    (tmp_path / "test_ok.py").write_text("def test_ok(): assert 1 + 1 == 2\n", encoding="utf-8")
    out = run_integration_harness(tmp_path)
    assert out["tests_passed"] is True
    assert out["execution"]["backend"] == "subprocess_restricted"
    assert out["execution"]["cleaned_up"] is True
    assert out["execution"]["network_allowed"] is False
