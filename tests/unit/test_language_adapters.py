"""Phase 1 PR G tests: extensible LanguageAdapter framework and coverage reporting."""

from __future__ import annotations

from pathlib import Path

from workers.intelligence.language_adapters import LanguageAdapterRegistry


def test_python_jsts_sql_and_unsupported_adapters(tmp_path: Path) -> None:
    reg = LanguageAdapterRegistry()

    py_ok = tmp_path / "app.py"
    py_ok.write_text(
        "import os\n"
        "from fastapi import FastAPI\n"
        "app = FastAPI()\n"
        "@app.get('/items')\n"
        "def list_items(): return []\n",
        encoding="utf-8",
    )
    res_py = reg.analyze_file(py_ok, "app.py")
    assert res_py.coverage_status == "full"
    assert "os" in res_py.imports
    assert res_py.routes[0]["path"] == "/items"

    # Syntax errors reported explicitly without fabricating claims
    py_bad = tmp_path / "broken.py"
    py_bad.write_text("def broken(:\n", encoding="utf-8")
    res_bad = reg.analyze_file(py_bad, "broken.py")
    assert res_bad.coverage_status == "parse_error"
    assert len(res_bad.unsupported_syntax) == 1
    assert res_bad.symbols == ()

    # JS/TS adapter
    ts_file = tmp_path / "routes.ts"
    ts_file.write_text(
        "import express from 'express';\n"
        "export interface Order { id: string; }\n"
        "router.post('/orders', handler);\n",
        encoding="utf-8",
    )
    res_ts = reg.analyze_file(ts_file, "routes.ts")
    assert res_ts.language == "TypeScript"
    assert "express" in res_ts.imports
    assert res_ts.models[0]["name"] == "Order"
    assert res_ts.routes[0]["path"] == "/orders"

    # SQL adapter
    sql_file = tmp_path / "001_init.sql"
    sql_file.write_text("CREATE TABLE IF NOT EXISTS users (id INT);\n", encoding="utf-8")
    res_sql = reg.analyze_file(sql_file, "001_init.sql")
    assert res_sql.models[0]["name"] == "users"

    # Unsupported extension explicitly reported
    rb_file = tmp_path / "app.rb"
    rb_file.write_text("puts 'hi'\n", encoding="utf-8")
    res_rb = reg.analyze_file(rb_file, "app.rb")
    assert res_rb.coverage_status == "unsupported"
    assert "No language adapter" in res_rb.unsupported_syntax[0]
