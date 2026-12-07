"""Simulation and mock-dependency runner interface (Milestone 7 prep)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationScenarioRequest:
    environment_id: str
    scenario_name: str


@dataclass(frozen=True)
class SimulationResult:
    environment_id: str
    scenario_name: str
    status: str


class SimulationRunner:
    """Manages mock dependencies and simulation scenarios."""

    def execute(self, request: SimulationScenarioRequest) -> SimulationResult:
        return SimulationResult(
            environment_id=request.environment_id,
            scenario_name=request.scenario_name,
            status="COMPLETED",
        )
