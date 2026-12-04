import pytest

from app.auth.permissions import ROLE_DASHBOARDS, Permission, has_permission
from app.auth.roles import Role


def test_admin_has_every_permission():
    assert all(has_permission(Role.ADMIN, p) for p in Permission)


@pytest.mark.parametrize("role", [Role.TEACHER, Role.GUARDIAN, Role.STUDENT])
def test_non_admins_cannot_manage_users_or_see_all_finance(role):
    assert not has_permission(role, Permission.USERS_MANAGE)
    assert not has_permission(role, Permission.FINANCE_READ_ALL)
    assert not has_permission(role, Permission.DASHBOARD_ADMIN)
    assert not has_permission(role, Permission.AUDIT_READ)


def test_each_role_only_gets_its_own_dashboard():
    dashboards = {
        Role.ADMIN: Permission.DASHBOARD_ADMIN,
        Role.TEACHER: Permission.DASHBOARD_TEACHER,
        Role.GUARDIAN: Permission.DASHBOARD_GUARDIAN,
        Role.STUDENT: Permission.DASHBOARD_STUDENT,
    }
    for role in Role:
        for other_role, perm in dashboards.items():
            assert has_permission(role, perm) == (role == other_role or role == Role.ADMIN)
        assert role in ROLE_DASHBOARDS


def test_only_teachers_record_attendance_and_write_reports():
    assert has_permission(Role.TEACHER, Permission.ATTENDANCE_RECORD)
    assert has_permission(Role.TEACHER, Permission.REPORTS_WRITE)
    for role in (Role.GUARDIAN, Role.STUDENT):
        assert not has_permission(role, Permission.ATTENDANCE_RECORD)
        assert not has_permission(role, Permission.REPORTS_WRITE)


def test_only_students_and_guardians_request_reschedule():
    for role in (Role.GUARDIAN, Role.STUDENT):
        assert has_permission(role, Permission.RESCHEDULE_REQUEST)
    assert not has_permission(Role.TEACHER, Permission.RESCHEDULE_REQUEST)
    assert has_permission(Role.TEACHER, Permission.RESCHEDULE_RESPOND)
