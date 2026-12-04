"""FastAPI dependencies. This is what everyone else in the team uses to protect endpoints.

    from app.auth.deps import get_current_active_user, require_roles, require_permissions, require_student_access
    from app.auth.permissions import Permission
    from app.auth.roles import Role

    @router.get("/admin/stats")
    def stats(user = Depends(require_roles(Role.ADMIN))): ...

    @router.post("/lessons/{lesson_id}/report")
    def write_report(user = Depends(require_permissions(Permission.REPORTS_WRITE))): ...

    @router.get("/students/{student_id}/lessons")        # path param MUST be named student_id
    def lessons(student_id: int, user = Depends(require_student_access)): ...
"""
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.access import can_access_student
from app.auth.permissions import Permission, has_permission
from app.auth.roles import Role
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User

_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Valid token + existing, active user + token not invalidated. Allows must_change_password users."""
    if credentials is None:
        raise _unauthorized("Not authenticated.")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired.")
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise _unauthorized("Invalid token.")

    user = db.get(User, user_id)
    if (
        user is None
        or not user.is_active
        or user.credential is None
        or payload.get("tv") != user.credential.token_version
    ):
        raise _unauthorized("Invalid token.")
    return user


def get_current_active_user(user: User = Depends(get_current_user)) -> User:
    """Use this for all normal endpoints. Users who must change their password are blocked until they do."""
    if user.must_change_password:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Password change required.")
    return user


def require_roles(*roles: Role):
    allowed = set(roles)

    def checker(user: User = Depends(get_current_active_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have permission to do this.")
        return user

    return checker


def require_permissions(*permissions: Permission):
    """User must have ALL the listed permissions."""

    def checker(user: User = Depends(get_current_active_user)) -> User:
        if not all(has_permission(user.role, p) for p in permissions):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have permission to do this.")
        return user

    return checker


def require_student_access(
    student_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> User:
    """Blocks access to a student the user is not allowed to see.

    Answers 404 (not 403) so nobody can probe which student ids exist.
    """
    if not can_access_student(db, user, student_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found.")
    return user
