"""Phase 3 PR P: Immutable source resolver with SHA-256 verification and traversal guards."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from workers.intelligence.snapshot import resolve_commit_sha


class SourceResolutionError(ValueError):
    """Raised when source files are missing, tampered, or attempt path traversal."""


@dataclass(frozen=True)
class ResolvedFile:
    origin_repo: str
    origin_commit: str
    rel_path: str
    sha256: str
    content: bytes


@dataclass(frozen=True)
class ResolvedSourceBundle:
    capability_name: str
    origin_repo: str
    origin_commit: str
    files: tuple[ResolvedFile, ...] = field(default_factory=tuple)
    license_notices: tuple[ResolvedFile, ...] = field(default_factory=tuple)

    def to_manifest_entries(self) -> list[dict[str, Any]]:
        return [
            {
                "capability_name": self.capability_name,
                "origin_repo": f.origin_repo,
                "origin_commit": f.origin_commit,
                "rel_path": f.rel_path,
                "sha256": f.sha256,
            }
            for f in self.files
        ]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_resolve_under(root: Path, rel_path: str) -> Path:
    if not rel_path or Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
        raise SourceResolutionError(f"Refusing path traversal: {rel_path!r}")
    candidate = root / rel_path
    if candidate.is_symlink():
        raise SourceResolutionError(f"Refusing symlink source file: {rel_path!r}")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root):
        raise SourceResolutionError(f"Resolved path escapes repository root: {rel_path!r}")
    return resolved


def resolve_capability_source(
    *,
    capability_name: str,
    repo_root: Path,
    repo_url: str,
    expected_commit: str,
    source_paths: list[str],
    expected_hashes: dict[str, str] | None = None,
) -> ResolvedSourceBundle:
    """Resolve and hash-verify exact source files and license notices from an immutable revision."""
    if not repo_root.is_dir():
        raise SourceResolutionError(f"Repository root not found: {repo_root}")
    if not source_paths:
        raise SourceResolutionError("At least one source path is required.")

    root = repo_root.resolve()
    actual_commit = resolve_commit_sha(root)
    if (
        expected_commit
        and expected_commit != "unversioned"
        and actual_commit != "unversioned"
        and actual_commit != expected_commit
    ):
        raise SourceResolutionError(
            f"Commit mismatch: expected {expected_commit}, got {actual_commit}"
        )
    effective_commit = expected_commit or actual_commit

    resolved_files: list[ResolvedFile] = []
    hashes = expected_hashes or {}
    for rel in source_paths:
        fpath = _safe_resolve_under(root, rel)
        if not fpath.is_file():
            raise SourceResolutionError(f"Missing required source file: {rel}")
        data = fpath.read_bytes()
        digest = _sha256_bytes(data)
        if rel in hashes and hashes[rel] != digest:
            raise SourceResolutionError(
                f"Source hash mismatch for {rel}: expected {hashes[rel]}, got {digest}"
            )
        resolved_files.append(
            ResolvedFile(
                origin_repo=repo_url,
                origin_commit=effective_commit,
                rel_path=Path(rel).as_posix(),
                sha256=digest,
                content=data,
            )
        )

    notices: list[ResolvedFile] = []
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE", "NOTICE.txt"):
        npath = root / name
        if npath.is_file() and not npath.is_symlink():
            ndata = npath.read_bytes()
            notices.append(
                ResolvedFile(
                    origin_repo=repo_url,
                    origin_commit=effective_commit,
                    rel_path=name,
                    sha256=_sha256_bytes(ndata),
                    content=ndata,
                )
            )

    return ResolvedSourceBundle(
        capability_name=capability_name,
        origin_repo=repo_url,
        origin_commit=effective_commit,
        files=tuple(resolved_files),
        license_notices=tuple(notices),
    )
