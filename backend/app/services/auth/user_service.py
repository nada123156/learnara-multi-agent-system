"""Admin operations on accounts."""
from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.roles import Role
from app.core.security import generate_temporary_password, hash_password, utcnow
from app.models.user import User, UserCredential
from app.services.auth.audit_hook import record_audit
from app.services.auth.auth_service import invalidate_all_sessions, normalize_email


def get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    return user


def create_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    role: Role,
    password: str | None = None,
    timezone: str = "UTC",
    actor: User | None = None,
) -> tuple[User, str | None]:
    """Returns (user, temporary_password). temporary_password is set only if we generated it.

    Accounts are always created by an Admin (no public sign-up), and the person must
    choose their own password on first login.
    """
    email = normalize_email(email)
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with this email already exists.")

    temporary = None
    if password is None:
        temporary = password = generate_temporary_password()

    user = User(
        email=email,
        full_name=full_name.strip(),
        role=role,
        timezone=timezone,
        credential=UserCredential(password_hash=hash_password(password), must_change_password=True),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two admins creating the same email at once
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with this email already exists.")
    record_audit(
        "user.created", actor_id=actor.id if actor else None, target_user_id=user.id, details={"role": role.value}
    )
    return user, temporary


def list_users(
    db: Session,
    *,
    role: Role | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[User]:
    stmt = select(User).order_by(User.id)
    if role is not None:
        stmt = stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)
    if search:
        like = f"%{search.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(User.email).like(like), func.lower(User.full_name).like(like)))
    return list(db.scalars(stmt.limit(limit).offset(offset)))


def _other_active_admins(db: Session, excluding_user_id: int) -> int:
    return db.scalar(
        select(func.count(User.id)).where(
            User.role == Role.ADMIN, User.is_active.is_(True), User.id != excluding_user_id
        )
    )


def update_user(
    db: Session,
    actor: User,
    user_id: int,
    *,
    full_name: str | None = None,
    role: Role | None = None,
    is_active: bool | None = None,
    timezone: str | None = None,
) -> User:
    user = get_user_or_404(db, user_id)
    changes_access = (role is not None and role != user.role) or (is_active is not None and is_active != user.is_active)

    if changes_access:
        if user.id == actor.id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot change your own role or active status.")
        loses_admin = user.role == Role.ADMIN and (
            (role is not None and role != Role.ADMIN) or is_active is False
        )
        if loses_admin and _other_active_admins(db, user.id) == 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "The system must keep at least one active Admin.")

    details = {}
    if full_name is not None and full_name.strip() != user.full_name:
        user.full_name = full_name.strip()
        details["full_name_changed"] = True
    if timezone is not None and timezone != user.timezone:
        user.timezone = timezone
        details["timezone"] = timezone
    if role is not None and role != user.role:
        details["role"] = {"from": user.role.value, "to": role.value}
        user.role = role
    if is_active is not None and is_active != user.is_active:
        details["is_active"] = is_active
        user.is_active = is_active

    if changes_access:
        invalidate_all_sessions(db, user)  # old tokens carry the old role: kill them now
    db.commit()
    if details:
        record_audit("user.updated", actor_id=actor.id, target_user_id=user.id, details=details)
    return user


def update_own_preferences(db: Session, user: User, *, timezone: str) -> User:
    user.timezone = timezone
    db.commit()
    return user


def admin_reset_password(db: Session, user_id: int, actor: User | None = None) -> str:
    user = get_user_or_404(db, user_id)
    temporary = generate_temporary_password()
    if user.credential is None:
        user.credential = UserCredential(password_hash=hash_password(temporary))
    credential = user.credential
    credential.password_hash = hash_password(temporary)
    credential.password_changed_at = utcnow()
    credential.must_change_password = True
    credential.failed_login_attempts = 0
    credential.locked_until = None
    invalidate_all_sessions(db, user)
    db.commit()
    record_audit("user.password_reset_by_admin", actor_id=actor.id if actor else None, target_user_id=user.id)
    return temporary
