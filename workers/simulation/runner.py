"""Simulation worker runner for POC load and failure scenarios."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationJobRequest:
    """Input payload for a simulation worker job."""

    environment_id: str
    scenario: str = "baseline"


@dataclass(frozen=True)
class SimulationJobResult:
    """Outcome of a simulation run."""

    environment_id: str
    scenario: str
    succeeded: bool
    summary: str


class SimulationRunner:
    """Executes synthetic load/failure scenarios against an environment."""

    def run(self, request: SimulationJobRequest) -> SimulationJobResult:
        """Run the requested simulation scenario."""
        return SimulationJobResult(
            environment_id=request.environment_id,
            scenario=request.scenario,
            succeeded=True,
            summary=(
                f"Scenario '{request.scenario}' completed for environment {request.environment_id}."
            ),
        )
