"""RBAC roles, permissions, and per-project membership enforcement."""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    """Canonical platform and project roles."""

    PLATFORM_ADMIN = "platform_admin"
    INFRA_ENGINEER = "infra_engineer"
    PROJECT_ADMIN = "project_admin"
    DEVELOPER = "developer"
    SECURITY_REVIEWER = "security_reviewer"
    READ_ONLY_VIEWER = "read_only_viewer"


class Permission(StrEnum):
    """Granular platform and project permissions."""

    PLATFORM_ADMINISTER = "platform:administer"
    INFRA_MANAGE = "infra:manage"
    PROJECT_CREATE = "project:create"
    PROJECT_READ = "project:read"
    ENV_CREATE = "env:create"
    ENV_DEPLOY = "env:deploy"
    SECURITY_READ = "security:read"


PLATFORM_WIDE_ROLES: frozenset[Role] = frozenset({Role.PLATFORM_ADMIN, Role.INFRA_ENGINEER})

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.PLATFORM_ADMIN: frozenset(Permission),
    Role.INFRA_ENGINEER: frozenset(
        {
            Permission.INFRA_MANAGE,
            Permission.PROJECT_READ,
            Permission.ENV_CREATE,
            Permission.SECURITY_READ,
        }
    ),
    Role.PROJECT_ADMIN: frozenset(
        {
            Permission.PROJECT_CREATE,
            Permission.PROJECT_READ,
            Permission.ENV_CREATE,
            Permission.ENV_DEPLOY,
            Permission.SECURITY_READ,
        }
    ),
    Role.DEVELOPER: frozenset(
        {
            Permission.PROJECT_READ,
            Permission.ENV_CREATE,
            Permission.ENV_DEPLOY,
        }
    ),
    Role.SECURITY_REVIEWER: frozenset(
        {
            Permission.PROJECT_READ,
            Permission.SECURITY_READ,
        }
    ),
    Role.READ_ONLY_VIEWER: frozenset({Permission.PROJECT_READ}),
}


def has_permission(
    role: Role,
    permission: Permission,
    *,
    is_project_member: bool = False,
) -> bool:
    """Check whether a role has the requested permission within its scope."""
    if permission not in ROLE_PERMISSIONS[role]:
        return False
    if role in PLATFORM_WIDE_ROLES:
        return True
    return is_project_member
