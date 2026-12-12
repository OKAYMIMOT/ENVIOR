"""Phase 1 PR G: Extensible Language Adapter Framework for Software DNA."""

from __future__ import annotations

import ast
import re
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class FileAnalysisResult:
    """Structured per-file analysis output with explicit parser version and coverage."""

    path: str
    language: str
    parser_version: str
    coverage_status: str  # full | partial | unsupported | parse_error
    imports: tuple[str, ...] = field(default_factory=tuple)
    symbols: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    routes: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    models: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    unsupported_syntax: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LanguageAdapter(ABC):
    """Common interface for pluggable language parsers/analyzers."""

    language: str
    extensions: frozenset[str]
    parser_version: str

    @abstractmethod
    def parse_file(self, path: Path, rel_path: str) -> FileAnalysisResult:
        """Analyze a single source file and return evidence-linked results."""


class PythonAstAdapter(LanguageAdapter):
    """AST-based Python analyzer using stdlib ast."""

    language = "Python"
    extensions = frozenset({".py"})
    parser_version = "python-ast-2.0"

    _HTTP_DECORATORS = frozenset({"get", "post", "put", "patch", "delete", "options", "head"})

    def parse_file(self, path: Path, rel_path: str) -> FileAnalysisResult:
        source = path.read_text(encoding="utf-8", errors="ignore")
        try:
            tree = ast.parse(source, filename=rel_path)
        except SyntaxError as exc:
            return FileAnalysisResult(
                path=rel_path,
                language=self.language,
                parser_version=self.parser_version,
                coverage_status="parse_error",
                unsupported_syntax=(f"SyntaxError at line {exc.lineno}: {exc.msg}",),
            )

        imports: list[str] = []
        symbols: list[dict[str, Any]] = []
        routes: list[dict[str, Any]] = []
        models: list[dict[str, Any]] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
            elif isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                symbols.append(
                    {"kind": "class", "name": node.name, "evidence": f"{rel_path}:{node.lineno}"}
                )
                if any(b in {"Base", "BaseModel", "SQLModel", "Model"} for b in bases):
                    models.append(
                        {"name": node.name, "bases": bases, "evidence": f"{rel_path}:{node.lineno}"}
                    )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append(
                    {
                        "kind": "async_function"
                        if isinstance(node, ast.AsyncFunctionDef)
                        else "function",
                        "name": node.name,
                        "evidence": f"{rel_path}:{node.lineno}",
                    }
                )
                for dec in node.decorator_list:
                    if (
                        isinstance(dec, ast.Call)
                        and isinstance(dec.func, ast.Attribute)
                        and dec.func.attr in self._HTTP_DECORATORS
                        and dec.args
                        and isinstance(dec.args[0], ast.Constant)
                        and isinstance(dec.args[0].value, str)
                    ):
                        routes.append(
                            {
                                "method": dec.func.attr.upper(),
                                "path": dec.args[0].value,
                                "handler": node.name,
                                "evidence": f"{rel_path}:{node.lineno}",
                            }
                        )

        return FileAnalysisResult(
            path=rel_path,
            language=self.language,
            parser_version=self.parser_version,
            coverage_status="full",
            imports=tuple(sorted(set(imports))),
            symbols=tuple(symbols),
            routes=tuple(routes),
            models=tuple(models),
        )


class JsTsAdapter(LanguageAdapter):
    """JavaScript/TypeScript structural analyzer with explicit partial-coverage reporting."""

    language = "TypeScript/JavaScript"
    extensions = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"})
    parser_version = "jsts-regex-2.0"

    _IMPORT_RE = re.compile(
        r"""(?:import\s+.*?\s+from\s+['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\))"""
    )
    _ROUTE_RE = re.compile(
        r"""\b(?:app|router|fastify)\.(get|post|put|patch|delete)\s*\(\s*['"`]([^'"`]+)['"`]""",
        re.IGNORECASE,
    )
    _MODEL_RE = re.compile(
        r"""^\s*(?:export\s+)?(?:interface|type|class)\s+([A-Z][A-Za-z0-9_]*)\b""",
        re.MULTILINE,
    )
    _FUNC_RE = re.compile(
        r"""^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(""",
        re.MULTILINE,
    )

    def parse_file(self, path: Path, rel_path: str) -> FileAnalysisResult:
        text = path.read_text(encoding="utf-8", errors="ignore")
        imports = sorted({m.group(1) or m.group(2) for m in self._IMPORT_RE.finditer(text)})
        routes = [
            {
                "method": m.group(1).upper(),
                "path": m.group(2),
                "handler": "js-route",
                "evidence": f"{rel_path}:{text.count(chr(10), 0, m.start()) + 1}",
            }
            for m in self._ROUTE_RE.finditer(text)
        ]
        models = [
            {
                "name": m.group(1),
                "bases": ["ts-type"],
                "evidence": f"{rel_path}:{text.count(chr(10), 0, m.start()) + 1}",
            }
            for m in self._MODEL_RE.finditer(text)
        ]
        symbols = [
            {
                "kind": "function",
                "name": m.group(1),
                "evidence": f"{rel_path}:{text.count(chr(10), 0, m.start()) + 1}",
            }
            for m in self._FUNC_RE.finditer(text)
        ]
        unsupported: list[str] = []
        if "decorator" in text or re.search(r"^\s*@[A-Za-z_]", text, re.MULTILINE):
            unsupported.append("TS/JS decorators are not fully parsed by regex adapter")
        return FileAnalysisResult(
            path=rel_path,
            language="TypeScript" if path.suffix in {".ts", ".tsx"} else "JavaScript",
            parser_version=self.parser_version,
            coverage_status="partial",
            imports=tuple(imports),
            symbols=tuple(symbols),
            routes=tuple(routes),
            models=tuple(models),
            unsupported_syntax=tuple(unsupported),
        )


class SqlAdapter(LanguageAdapter):
    """SQL schema/migration analyzer extracting CREATE TABLE definitions."""

    language = "SQL"
    extensions = frozenset({".sql"})
    parser_version = "sql-ddl-1.0"

    _TABLE_RE = re.compile(
        r"""CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["`]?([A-Za-z_][A-Za-z0-9_.]*)["`]?""",
        re.IGNORECASE,
    )

    def parse_file(self, path: Path, rel_path: str) -> FileAnalysisResult:
        text = path.read_text(encoding="utf-8", errors="ignore")
        models = [
            {
                "name": m.group(1),
                "bases": ["sql-table"],
                "evidence": f"{rel_path}:{text.count(chr(10), 0, m.start()) + 1}",
            }
            for m in self._TABLE_RE.finditer(text)
        ]
        return FileAnalysisResult(
            path=rel_path,
            language=self.language,
            parser_version=self.parser_version,
            coverage_status="partial",
            models=tuple(models),
        )


class LanguageAdapterRegistry:
    """Registry of language adapters with coverage and parser-version tracking."""

    def __init__(self, adapters: list[LanguageAdapter] | None = None) -> None:
        self._by_ext: dict[str, LanguageAdapter] = {}
        for adapter in adapters or [PythonAstAdapter(), JsTsAdapter(), SqlAdapter()]:
            self.register(adapter)

    def register(self, adapter: LanguageAdapter) -> None:
        for ext in adapter.extensions:
            self._by_ext[ext.lower()] = adapter

    def get_adapter(self, path: Path) -> LanguageAdapter | None:
        return self._by_ext.get(path.suffix.lower())

    def analyze_file(self, path: Path, rel_path: str) -> FileAnalysisResult:
        adapter = self.get_adapter(path)
        if adapter is None:
            return FileAnalysisResult(
                path=rel_path,
                language="Unknown",
                parser_version="none",
                coverage_status="unsupported",
                unsupported_syntax=(f"No language adapter registered for '{path.suffix}'",),
            )
        return adapter.parse_file(path, rel_path)
