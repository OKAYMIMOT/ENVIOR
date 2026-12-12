"""Unit tests for the interactive Envior CLI TUI."""

from __future__ import annotations

from unittest.mock import patch

from packages.envior_cli import tui


def test_tui_health_and_exit() -> None:
    inputs = iter(["1", "", "0"])
    with patch("packages.envior_cli.cli.api_request", return_value={"status": "ok"}) as mock_req:
        code = tui.run_tui(
            config={"url": "https://enviorlab.app", "token": "t", "role": "platform_admin"},
            input_fn=lambda _prompt: next(inputs),
            clear_screen=False,
        )
    assert code == 0
    mock_req.assert_called_once_with(
        "GET",
        "/health",
        config={"url": "https://enviorlab.app", "token": "t", "role": "platform_admin"},
    )
