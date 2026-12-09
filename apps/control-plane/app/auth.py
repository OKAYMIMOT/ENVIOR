"""RBAC FastAPI dependencies for Control Plane routes."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Header, HTTPException, status

from packages.common_models.rbac import Permission, Role, has_permission


def require_permission(permission: Permission) -> Callable[[str], Role]:
    """Return a FastAPI dependency that enforces the given RBAC permission."""

    def _dependency(x_user_role: str = Header(default=Role.DEVELOPER.value)) -> Role:
        try:
            role = Role(x_user_role)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Unknown role: {x_user_role}",
            ) from exc
        if not has_permission(role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role.value}' lacks permission '{permission.value}'.",
            )
        return role

    return _dependency
