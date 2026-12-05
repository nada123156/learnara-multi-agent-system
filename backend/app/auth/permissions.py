"""Role -> permission matrix. This is the single source of truth for "who can do what".

Two layers of protection:
  1. Permission (this file): can this ROLE use this kind of feature at all?
  2. Data scope (access.py):  can this USER see THIS student's data?

`*_SCOPED` permissions mean "only your own/linked/assigned records": the endpoint must
also call `require_student_access` (or filter with `accessible_student_ids`).
"""
from enum import Enum

from app.auth.roles import Role


class Permission(str, Enum):
    # Dashboards
    DASHBOARD_ADMIN = "dashboard:admin"
    DASHBOARD_TEACHER = "dashboard:teacher"
    DASHBOARD_GUARDIAN = "dashboard:guardian"
    DASHBOARD_STUDENT = "dashboard:student"

    # Accounts & system
    USERS_MANAGE = "users:manage"
    AUDIT_READ = "audit:read"
    AGENTS_MONITOR = "agents:monitor"
    TRIAL_REQUESTS_MANAGE = "trial_requests:manage"

    # Students
    STUDENTS_READ_ALL = "students:read_all"
    STUDENTS_READ_SCOPED = "students:read_scoped"
    STUDENTS_MANAGE = "students:manage"

    # Teachers
    TEACHERS_READ_ALL = "teachers:read_all"
    TEACHERS_MANAGE = "teachers:manage"
    AVAILABILITY_MANAGE_OWN = "availability:manage_own"
    AVAILABILITY_REVIEW = "availability:review"

    # Lessons
    LESSONS_READ_ALL = "lessons:read_all"
    LESSONS_READ_SCOPED = "lessons:read_scoped"
    LESSONS_MANAGE = "lessons:manage"

    # Attendance & reports
    ATTENDANCE_RECORD = "attendance:record"
    ATTENDANCE_REVIEW = "attendance:review"
    REPORTS_WRITE = "reports:write"
    REPORTS_READ_ALL = "reports:read_all"
    REPORTS_READ_SCOPED = "reports:read_scoped"

    # Rescheduling & leave
    RESCHEDULE_REQUEST = "reschedule:request"
    RESCHEDULE_RESPOND = "reschedule:respond"
    RESCHEDULE_MANAGE = "reschedule:manage"
    LEAVE_REQUEST_TEACHER = "leave:request_teacher"
    LEAVE_REQUEST_STUDENT = "leave:request_student"
    LEAVE_APPROVE = "leave:approve"

    # Finance
    FINANCE_READ_ALL = "finance:read_all"
    FINANCE_APPROVE = "finance:approve"
    EARNINGS_READ_OWN = "earnings:read_own"

    # Everyone
    NOTIFICATIONS_READ_OWN = "notifications:read_own"


P = Permission

_COMMON = {P.NOTIFICATIONS_READ_OWN}

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(Permission),  # Admin can do everything
    Role.TEACHER: frozenset(
        _COMMON
        | {
            P.DASHBOARD_TEACHER,
            P.STUDENTS_READ_SCOPED,  # only students assigned to this teacher
            P.LESSONS_READ_SCOPED,
            P.AVAILABILITY_MANAGE_OWN,
            P.ATTENDANCE_RECORD,
            P.REPORTS_WRITE,
            P.REPORTS_READ_SCOPED,
            P.RESCHEDULE_RESPOND,
            P.LEAVE_REQUEST_TEACHER,
            P.EARNINGS_READ_OWN,
        }
    ),
    Role.GUARDIAN: frozenset(
        _COMMON
        | {
            P.DASHBOARD_GUARDIAN,
            P.STUDENTS_READ_SCOPED,  # only linked students
            P.LESSONS_READ_SCOPED,
            P.REPORTS_READ_SCOPED,
            P.RESCHEDULE_REQUEST,
            P.LEAVE_REQUEST_STUDENT,
        }
    ),
    Role.STUDENT: frozenset(
        _COMMON
        | {
            P.DASHBOARD_STUDENT,
            P.STUDENTS_READ_SCOPED,  # only themselves
            P.LESSONS_READ_SCOPED,
            P.REPORTS_READ_SCOPED,
            P.RESCHEDULE_REQUEST,
            P.LEAVE_REQUEST_STUDENT,
        }
    ),
}

ROLE_DASHBOARDS: dict[Role, list[str]] = {
    Role.ADMIN: ["admin"],
    Role.TEACHER: ["teacher"],
    Role.GUARDIAN: ["guardian"],
    Role.STUDENT: ["student"],
}


def permissions_for(role: Role) -> frozenset[Permission]:
    return ROLE_PERMISSIONS.get(role, frozenset())


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in permissions_for(role)
