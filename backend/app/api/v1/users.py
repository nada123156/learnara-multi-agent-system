"""Admin-only account management."""
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import require_permissions
from app.auth.permissions import Permission
from app.auth.roles import Role
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    TemporaryPasswordResponse,
    UserCreate,
    UserCreatedResponse,
    UserOut,
    UserUpdate,
)
from app.services.auth import user_service

router = APIRouter(prefix="/users", tags=["Users (Admin)"])

admin_only = require_permissions(Permission.USERS_MANAGE)


@router.post("", response_model=UserCreatedResponse, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    user, temporary = user_service.create_user(
        db,
        email=body.email,
        full_name=body.full_name,
        role=body.role,
        password=body.password,
        timezone=body.timezone,
        actor=actor,
    )
    return UserCreatedResponse(user=UserOut.model_validate(user), temporary_password=temporary)


@router.get("", response_model=list[UserOut])
def list_users(
    role: Role | None = None,
    is_active: bool | None = None,
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(admin_only),
    db: Session = Depends(get_db),
):
    return user_service.list_users(db, role=role, is_active=is_active, search=search, limit=limit, offset=offset)


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, _: User = Depends(admin_only), db: Session = Depends(get_db)):
    return user_service.get_user_or_404(db, user_id)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int, body: UserUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)
):
    return user_service.update_user(
        db, actor, user_id, full_name=body.full_name, role=body.role, is_active=body.is_active, timezone=body.timezone
    )


@router.post("/{user_id}/reset-password", response_model=TemporaryPasswordResponse)
def reset_password(user_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Sets a new temporary password (shown once). The user must change it at next login."""
    return TemporaryPasswordResponse(temporary_password=user_service.admin_reset_password(db, user_id, actor))
