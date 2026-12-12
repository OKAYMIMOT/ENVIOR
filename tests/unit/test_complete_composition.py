"""Phase 3 PR S tests: complete multi-repo application composition running in isolated sandbox."""

from __future__ import annotations

from pathlib import Path

from workers.foundry.composer import compose_application
from workers.foundry.source_resolver import resolve_capability_source


def test_complete_multi_repo_application_composition_and_sandbox_e2e(tmp_path: Path) -> None:
    # Independent repo 1: auth token verifier
    repo_auth = tmp_path / "repo_auth"
    repo_auth.mkdir()
    (repo_auth / "LICENSE").write_text("MIT License", encoding="utf-8")
    (repo_auth / "verifier.py").write_text(
        "def verify_api_key(key: str | None) -> bool:\n    return key == 'secret-ops-key'\n",
        encoding="utf-8",
    )

    # Independent repo 2: pricing & tax calculator
    repo_billing = tmp_path / "repo_billing"
    repo_billing.mkdir()
    (repo_billing / "LICENSE").write_text("Apache License 2.0", encoding="utf-8")
    (repo_billing / "calculator.py").write_text(
        "def compute_invoice_total(subtotal: float, tax_rate: float = 0.1) -> float:\n"
        "    return round(subtotal * (1.0 + tax_rate), 2)\n",
        encoding="utf-8",
    )

    b_auth = resolve_capability_source(
        capability_name="auth-verifier",
        repo_root=repo_auth,
        repo_url="https://github.com/org/repo-auth",
        expected_commit="a" * 40,
        source_paths=["verifier.py"],
    )
    b_billing = resolve_capability_source(
        capability_name="billing-calc",
        repo_root=repo_billing,
        repo_url="https://github.com/org/repo-billing",
        expected_commit="b" * 40,
        source_paths=["calculator.py"],
    )

    app_code = (
        "from fastapi import FastAPI, Header, HTTPException\n"
        "from reused.auth_verifier.verifier import verify_api_key\n"
        "from reused.billing_calc.calculator import compute_invoice_total\n\n"
        "app = FastAPI(title='composed-billing-ops')\n\n"
        "@app.post('/api/v1/invoices/quote')\n"
        "def quote(payload: dict[str, float], x_api_key: str | None = Header(default=None)):\n"
        "    if not verify_api_key(x_api_key):\n"
        "        raise HTTPException(status_code=401, detail='Unauthorized')\n"
        "    total = compute_invoice_total(payload['subtotal'], payload.get('tax_rate', 0.1))\n"
        "    return {'subtotal': payload['subtotal'], 'total': total}\n"
    )
    e2e_test = (
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n\n"
        "client = TestClient(app)\n\n"
        "def test_quote_workflow_auth_and_calculation():\n"
        "    unauth = client.post('/api/v1/invoices/quote', json={'subtotal': 100.0})\n"
        "    assert unauth.status_code == 401\n"
        "    ok = client.post(\n"
        "        '/api/v1/invoices/quote',\n"
        "        headers={'X-API-Key': 'secret-ops-key'},\n"
        "        json={'subtotal': 100.0, 'tax_rate': 0.15},\n"
        "    )\n"
        "    assert ok.status_code == 200\n"
        "    assert ok.json()['total'] == 115.0\n"
    )

    report = compose_application(
        project_name="composed-billing-ops",
        bundles=[b_auth, b_billing],
        output_root=tmp_path / "composed",
        app_module_code=app_code,
        e2e_test_code=e2e_test,
        run_in_sandbox=True,
    )

    assert len(report["independent_source_repos"]) == 2
    assert report["reused_file_count"] == 2
    assert report["tests_passed"] is True
    assert (Path(report["workspace_path"]) / "composition.report.json").is_file()
