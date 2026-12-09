"""Environment lifecycle state machine (15 states, auditable transitions)."""

from __future__ import annotations

from enum import StrEnum


class EnvironmentState(StrEnum):
    """Canonical environment lifecycle states."""

    REQUESTED = "REQUESTED"
    VALIDATING = "VALIDATING"
    QUEUED = "QUEUED"
    PROVISIONING = "PROVISIONING"
    CONFIGURING = "CONFIGURING"
    DEPLOYING = "DEPLOYING"
    HEALTH_CHECK = "HEALTH_CHECK"
    READY = "READY"
    TESTING = "TESTING"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    RESETTING = "RESETTING"
    FAILED = "FAILED"
    DESTROYING = "DESTROYING"
    DESTROYED = "DESTROYED"


ALLOWED_TRANSITIONS: dict[EnvironmentState, frozenset[EnvironmentState]] = {
    EnvironmentState.REQUESTED: frozenset({EnvironmentState.VALIDATING, EnvironmentState.FAILED}),
    EnvironmentState.VALIDATING: frozenset({EnvironmentState.QUEUED, EnvironmentState.FAILED}),
    EnvironmentState.QUEUED: frozenset({EnvironmentState.PROVISIONING, EnvironmentState.FAILED}),
    EnvironmentState.PROVISIONING: frozenset(
        {EnvironmentState.CONFIGURING, EnvironmentState.FAILED}
    ),
    EnvironmentState.CONFIGURING: frozenset({EnvironmentState.DEPLOYING, EnvironmentState.FAILED}),
    EnvironmentState.DEPLOYING: frozenset({EnvironmentState.HEALTH_CHECK, EnvironmentState.FAILED}),
    EnvironmentState.HEALTH_CHECK: frozenset({EnvironmentState.READY, EnvironmentState.FAILED}),
    EnvironmentState.READY: frozenset(
        {
            EnvironmentState.TESTING,
            EnvironmentState.STOPPING,
            EnvironmentState.RESETTING,
            EnvironmentState.DESTROYING,
            EnvironmentState.FAILED,
        }
    ),
    EnvironmentState.TESTING: frozenset({EnvironmentState.READY, EnvironmentState.FAILED}),
    EnvironmentState.STOPPING: frozenset({EnvironmentState.STOPPED, EnvironmentState.FAILED}),
    EnvironmentState.STOPPED: frozenset(
        {EnvironmentState.PROVISIONING, EnvironmentState.DESTROYING, EnvironmentState.FAILED}
    ),
    EnvironmentState.RESETTING: frozenset({EnvironmentState.PROVISIONING, EnvironmentState.FAILED}),
    EnvironmentState.FAILED: frozenset({EnvironmentState.RESETTING, EnvironmentState.DESTROYING}),
    EnvironmentState.DESTROYING: frozenset({EnvironmentState.DESTROYED, EnvironmentState.FAILED}),
    EnvironmentState.DESTROYED: frozenset(),
}


class InvalidStateTransitionError(ValueError):
    """Raised when an environment attempts a disallowed state transition."""


def validate_transition(current: EnvironmentState, target: EnvironmentState) -> None:
    """Validate that transitioning from current to target is permitted."""
    if target not in ALLOWED_TRANSITIONS[current]:
        raise InvalidStateTransitionError(
            f"Transition from {current.value} to {target.value} is not allowed."
        )
