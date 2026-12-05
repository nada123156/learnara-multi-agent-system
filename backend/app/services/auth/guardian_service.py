"""Guardian <-> student links (one guardian, many students)."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.roles import Role
from app.models.guardian_link import GuardianStudentLink
from app.models.user import User
from app.services.auth.audit_hook import record_audit


def _get_guardian(db: Session, guardian_user_id: int) -> User:
    user = db.get(User, guardian_user_id)
    if user is None or user.role != Role.GUARDIAN:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Guardian not found.")
    return user


def link_student(
    db: Session,
    guardian_user_id: int,
    student_id: int,
    relationship_label: str | None = None,
    actor: User | None = None,
) -> GuardianStudentLink:
    _get_guardian(db, guardian_user_id)
    # TODO(Person 4): verify that student_id exists in the students table.
    link = GuardianStudentLink(
        guardian_user_id=guardian_user_id, student_id=student_id, relationship_label=relationship_label
    )
    db.add(link)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This student is already linked to this guardian.")
    record_audit(
        "guardian.student_linked",
        actor_id=actor.id if actor else None,
        target_user_id=guardian_user_id,
        details={"student_id": student_id},
    )
    return link


def unlink_student(db: Session, guardian_user_id: int, student_id: int, actor: User | None = None) -> None:
    link = db.scalar(
        select(GuardianStudentLink).where(
            GuardianStudentLink.guardian_user_id == guardian_user_id,
            GuardianStudentLink.student_id == student_id,
        )
    )
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Link not found.")
    db.delete(link)
    db.commit()
    record_audit(
        "guardian.student_unlinked",
        actor_id=actor.id if actor else None,
        target_user_id=guardian_user_id,
        details={"student_id": student_id},
    )


def list_links(db: Session, guardian_user_id: int) -> list[GuardianStudentLink]:
    return list(
        db.scalars(
            select(GuardianStudentLink)
            .where(GuardianStudentLink.guardian_user_id == guardian_user_id)
            .order_by(GuardianStudentLink.student_id)
        )
    )
