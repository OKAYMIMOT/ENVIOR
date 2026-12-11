"""Phase 9: Provider-neutral Model Gateway (routing, secret redaction, budgets, caching)."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

_REDACT_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
]


def redact_secrets(text: str) -> str:
    """Redact common credential patterns before sending content to any model provider."""
    cleaned = text
    for pat in _REDACT_PATTERNS:
        cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned


@dataclass
class ModelGateway:
    """Provider-neutral model router with local-first preference, budgets, and caching."""

    local_provider: Callable[[str], str] | None = None
    remote_provider: Callable[[str], str] | None = None
    max_prompt_chars: int = 32_000
    _cache: dict[str, str] = field(default_factory=dict)

    def invoke(self, *, task_type: str, prompt: str, prefer_local: bool = True) -> dict[str, Any]:
        """Route a task with secret redaction, budget enforcement, and content-hash caching."""
        if len(prompt) > self.max_prompt_chars:
            raise ValueError(f"Prompt exceeds budget ({len(prompt)} > {self.max_prompt_chars}).")

        sanitized = redact_secrets(prompt)
        cache_key = hashlib.sha256(f"{task_type}:{sanitized}".encode()).hexdigest()
        if cache_key in self._cache:
            return {"provider": "cache", "cached": True, "output": self._cache[cache_key]}

        if prefer_local and self.local_provider is not None:
            out = self.local_provider(sanitized)
            provider = "local"
        elif self.remote_provider is not None:
            out = self.remote_provider(sanitized)
            provider = "remote"
        else:
            raise RuntimeError("No model provider configured (no-local-model fallback exhausted).")

        self._cache[cache_key] = out
        return {"provider": provider, "cached": False, "output": out}
