from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.auth.deps import require_permissions, require_roles
from app.auth.permissions import Permission
from app.auth.roles import Role
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import GuardianLinkCreate, GuardianLinkOut
from app.services.auth import guardian_service

router = APIRouter(prefix="/guardians", tags=["Guardians"])


# NOTE: "/me/students" is declared BEFORE "/{guardian_id}/students" so "me" is not parsed as an id.
@router.get("/me/students", response_model=list[GuardianLinkOut])
def my_students(user: User = Depends(require_roles(Role.GUARDIAN)), db: Session = Depends(get_db)):
    """The students linked to the logged-in guardian (siblings included)."""
    return guardian_service.list_links(db, user.id)


@router.get("/{guardian_id}/students", response_model=list[GuardianLinkOut])
def guardian_students(
    guardian_id: int, _: User = Depends(require_permissions(Permission.USERS_MANAGE)), db: Session = Depends(get_db)
):
    return guardian_service.list_links(db, guardian_id)


@router.post("/{guardian_id}/students", response_model=GuardianLinkOut, status_code=status.HTTP_201_CREATED)
def link_student(
    guardian_id: int,
    body: GuardianLinkCreate,
    actor: User = Depends(require_permissions(Permission.USERS_MANAGE)),
    db: Session = Depends(get_db),
):
    return guardian_service.link_student(db, guardian_id, body.student_id, body.relationship_label, actor)


@router.delete("/{guardian_id}/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_student(
    guardian_id: int,
    student_id: int,
    actor: User = Depends(require_permissions(Permission.USERS_MANAGE)),
    db: Session = Depends(get_db),
):
    guardian_service.unlink_student(db, guardian_id, student_id, actor)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
