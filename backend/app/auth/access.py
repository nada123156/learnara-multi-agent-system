"""Data isolation: which students' data can THIS user touch?

  Admin    -> everyone
  Guardian -> only students linked to them (built in, uses guardian_student_links)
  Student  -> only themselves        (provided by Person 4, see register_*)
  Teacher  -> only assigned students (provided by Person 5, see register_*)

Until Persons 4/5 register their providers, Students and Teachers get NO access
(secure by default).

HOW TO PLUG IN (in your own module, run once at startup, e.g. in app/main.py):

    from app.auth.access import register_own_student_provider, register_teacher_student_provider

    def own_student_ids(db, user) -> set[int]:           # Person 4
        return {s.id for s in db.query(Student).filter(Student.user_id == user.id)}
    register_own_student_provider(own_student_ids)

    def teacher_student_ids(db, user) -> set[int]:       # Person 5
        ...  # student ids currently assigned to this teacher
    register_teacher_student_provider(teacher_student_ids)
"""
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.roles import Role
from app.models.guardian_link import GuardianStudentLink
from app.models.user import User

StudentIdsProvider = Callable[[Session, User], set[int]]

_own_student_provider: StudentIdsProvider | None = None
_teacher_student_provider: StudentIdsProvider | None = None


def register_own_student_provider(provider: StudentIdsProvider) -> None:
    global _own_student_provider
    _own_student_provider = provider


def register_teacher_student_provider(provider: StudentIdsProvider) -> None:
    global _teacher_student_provider
    _teacher_student_provider = provider


def reset_providers() -> None:
    """For tests."""
    global _own_student_provider, _teacher_student_provider
    _own_student_provider = None
    _teacher_student_provider = None


def accessible_student_ids(db: Session, user: User) -> set[int] | None:
    """Return the set of student ids the user may access, or None meaning 'all students' (Admin).

    Use it to filter list endpoints:  ids = accessible_student_ids(db, user); if ids is not None: query = query.filter(Student.id.in_(ids))
    """
    if user.role == Role.ADMIN:
        return None
    if user.role == Role.GUARDIAN:
        rows = db.scalars(
            select(GuardianStudentLink.student_id).where(GuardianStudentLink.guardian_user_id == user.id)
        )
        return set(rows)
    if user.role == Role.STUDENT:
        return set(_own_student_provider(db, user)) if _own_student_provider else set()
    if user.role == Role.TEACHER:
        return set(_teacher_student_provider(db, user)) if _teacher_student_provider else set()
    return set()


def can_access_student(db: Session, user: User, student_id: int) -> bool:
    ids = accessible_student_ids(db, user)
    return ids is None or student_id in ids
