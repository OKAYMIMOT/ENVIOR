"""Interactive terminal UI (TUI) for the Envior Control Plane CLI."""

from __future__ import annotations

import json
import os
import urllib.parse
from collections.abc import Callable
from typing import Any

from packages.envior_cli import cli

ANSI_RESET = "\033[0m"
ANSI_BOLD = "\033[1m"
ANSI_DIM = "\033[2m"
ANSI_CYAN = "\033[36m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_RED = "\033[31m"


def _clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def _print_header(url: str) -> None:
    print(
        f"{ANSI_BOLD}{ANSI_CYAN}============================================================{ANSI_RESET}"
    )
    print(f"{ANSI_BOLD}  ENVIOR — Software Intelligence Foundry (Interactive CLI){ANSI_RESET}")
    print(f"{ANSI_DIM}  Target: {url}{ANSI_RESET}")
    print(
        f"{ANSI_BOLD}{ANSI_CYAN}============================================================{ANSI_RESET}"
    )
    print()
    print(f"  {ANSI_BOLD}[1]{ANSI_RESET} Health Check")
    print(f"  {ANSI_BOLD}[2]{ANSI_RESET} List Registered Repositories")
    print(f"  {ANSI_BOLD}[3]{ANSI_RESET} Ingest & Analyze a Repository")
    print(f"  {ANSI_BOLD}[4]{ANSI_RESET} Search Reusable Capabilities")
    print(f"  {ANSI_BOLD}[5]{ANSI_RESET} Search Engineering Memory")
    print(f"  {ANSI_BOLD}[6]{ANSI_RESET} Plan a New Product (Intake + Plan)")
    print(f"  {ANSI_BOLD}[7]{ANSI_RESET} Run Security Gate on a Repo")
    print(f"  {ANSI_BOLD}[8]{ANSI_RESET} Generate Repo Evolution Plan")
    print(f"  {ANSI_BOLD}[9]{ANSI_RESET} List Projects & Environments")
    print(f"  {ANSI_BOLD}[0]{ANSI_RESET} Exit to PowerShell")
    print()


def _print_result(title: str, data: Any) -> None:
    print(f"\n{ANSI_BOLD}{ANSI_GREEN}--- {title} ---{ANSI_RESET}")
    print(json.dumps(data, indent=2))
    print()


def run_tui(
    config: dict[str, str],
    input_fn: Callable[[str], str] = input,
    clear_screen: bool = True,
) -> int:
    """Run the interactive numbered menu loop."""
    while True:
        if clear_screen:
            _clear()
        _print_header(config["url"])
        try:
            choice = input_fn("Select an option [0-9]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting Envior CLI.")
            return cli.EXIT_OK

        if choice == "0" or choice.lower() in {"q", "quit", "exit"}:
            print("Returning to shell. You can still run `envior --help` anytime.")
            return cli.EXIT_OK

        try:
            if choice == "1":
                res = cli.api_request("GET", "/health", config=config)
                _print_result("Health Check", res)
            elif choice == "2":
                res = cli.api_request("GET", "/api/v1/repositories", config=config)
                _print_result("Registered Repositories", res)
            elif choice == "3":
                name = input_fn("Repository name: ").strip()
                local_path = input_fn("Local path (e.g. C:\\Users\\miles\\myrepo): ").strip()
                source_url = input_fn("GitHub URL (optional, press Enter to skip): ").strip()
                if not name or not local_path:
                    print(f"{ANSI_YELLOW}Name and local path are required.{ANSI_RESET}")
                else:
                    repo = cli.api_request(
                        "POST",
                        "/api/v1/repositories",
                        {
                            "name": name,
                            "local_path": local_path,
                            "source_url": source_url,
                            "commit_sha": "HEAD",
                        },
                        config=config,
                    )
                    _print_result("Repository Registered", repo)
                    repo_id = repo.get("id") if isinstance(repo, dict) else None
                    if repo_id:
                        dna = cli.api_request(
                            "POST", f"/api/v1/repositories/{repo_id}/analyze", config=config
                        )
                        _print_result("Software DNA Analysis", dna)
                        caps = cli.api_request(
                            "POST",
                            f"/api/v1/repositories/{repo_id}/extract-capabilities",
                            config=config,
                        )
                        _print_result("Extracted Capabilities", caps)
            elif choice == "4":
                q = input_fn("Search query (press Enter for all): ").strip()
                qs = urllib.parse.quote(q)
                res = cli.api_request("GET", f"/api/v1/capabilities?q={qs}", config=config)
                _print_result("Capabilities", res)
            elif choice == "5":
                q = input_fn("Memory search query (press Enter for all): ").strip()
                qs = urllib.parse.quote(q)
                res = cli.api_request("GET", f"/api/v1/engineering-memory?q={qs}", config=config)
                _print_result("Engineering Memory", res)
            elif choice == "6":
                project_name = input_fn("New project name: ").strip()
                prompt = input_fn("Describe what you want to build: ").strip()
                language = input_fn("Target language [python]: ").strip() or "python"
                if not project_name or not prompt:
                    print(f"{ANSI_YELLOW}Project name and description are required.{ANSI_RESET}")
                else:
                    intake = cli.api_request(
                        "POST",
                        "/api/v1/compositions/intake",
                        {"project_name": project_name, "prompt": prompt},
                        config=config,
                    )
                    _print_result("Requirements Intake", intake)
                    plan = cli.api_request(
                        "POST",
                        "/api/v1/compositions/plan",
                        {
                            "project_name": project_name,
                            "requirements": prompt,
                            "target_stack": {"language": language},
                            "candidates": [],
                        },
                        config=config,
                    )
                    _print_result("Reuse-First Build Plan", plan)
            elif choice == "7":
                repo_path = input_fn("Repo path to scan (e.g. C:\\Users\\miles\\ENVIOR): ").strip()
                if not repo_path:
                    print(f"{ANSI_YELLOW}Repo path is required.{ANSI_RESET}")
                else:
                    res = cli.api_request(
                        "POST",
                        "/api/v1/security/gate",
                        {"repo_path": repo_path},
                        config=config,
                    )
                    _print_result("Security Gate Result", res)
            elif choice == "8":
                project_name = input_fn("Project name: ").strip()
                repo_path = input_fn("Local repo path: ").strip()
                if not project_name or not repo_path:
                    print(f"{ANSI_YELLOW}Project name and repo path are required.{ANSI_RESET}")
                else:
                    res = cli.api_request(
                        "POST",
                        "/api/v1/compositions/evolution/plan",
                        {"project_name": project_name, "repo_path": repo_path},
                        config=config,
                    )
                    _print_result("Evolution Plan", res)
            elif choice == "9":
                projects = cli.api_request("GET", "/api/v1/projects", config=config)
                envs = cli.api_request("GET", "/api/v1/environments", config=config)
                _print_result("Projects", projects)
                _print_result("Environments", envs)
            else:
                print(f"{ANSI_YELLOW}Invalid option '{choice}'. Please enter 0-9.{ANSI_RESET}")
        except SystemExit as exc:
            print(f"{ANSI_RED}Request failed (exit code {exc.code}).{ANSI_RESET}")
        except Exception as exc:  # noqa: BLE001
            print(f"{ANSI_RED}Error: {exc}{ANSI_RESET}")

        try:
            input_fn("Press Enter to return to menu...")
        except (EOFError, KeyboardInterrupt):
            return cli.EXIT_OK
