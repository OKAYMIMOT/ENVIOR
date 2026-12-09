"""Reporting worker runner for POC validation summaries."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReportJobRequest:
    """Input payload for a reporting worker job."""

    environment_id: str
    report_format: str = "markdown"


@dataclass(frozen=True)
class ReportJobResult:
    """Generated report artifact metadata."""

    environment_id: str
    report_format: str
    content: str


class ReportingRunner:
    """Generates summary reports for a POC environment."""

    def run(self, request: ReportJobRequest) -> ReportJobResult:
        """Generate a summary report."""
        return ReportJobResult(
            environment_id=request.environment_id,
            report_format=request.report_format,
            content=f"# POC Report ({request.environment_id})\n\nStatus: READY\n",
        )
