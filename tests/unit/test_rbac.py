"""Unit tests for RBAC roles and per-project membership isolation."""

from packages.common_models.rbac import Permission, Role, has_permission


def test_platform_admin_has_all_permissions() -> None:
    assert has_permission(Role.PLATFORM_ADMIN, Permission.PLATFORM_ADMINISTER)
    assert has_permission(Role.PLATFORM_ADMIN, Permission.ENV_DEPLOY)


def test_developer_requires_project_membership() -> None:
    assert has_permission(Role.DEVELOPER, Permission.ENV_DEPLOY, is_project_member=True)
    assert not has_permission(Role.DEVELOPER, Permission.ENV_DEPLOY, is_project_member=False)


def test_viewer_cannot_deploy() -> None:
    assert has_permission(Role.READ_ONLY_VIEWER, Permission.PROJECT_READ, is_project_member=True)
    assert not has_permission(Role.READ_ONLY_VIEWER, Permission.ENV_DEPLOY, is_project_member=True)
