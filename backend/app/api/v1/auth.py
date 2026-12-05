from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_active_user, get_current_user
from app.auth.permissions import ROLE_DASHBOARDS, permissions_for
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MeResponse,
    MessageResponse,
    MyPreferencesUpdate,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from app.services.auth import auth_service, user_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    return auth_service.login(db, body.email, body.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh(db, body.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(body: LogoutRequest, db: Session = Depends(get_db)):
    """Revokes the given refresh token. The short-lived access token simply expires."""
    auth_service.logout(db, body.refresh_token)
    return MessageResponse(message="Logged out.")


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Logs the user out of every device immediately."""
    auth_service.logout_all(db, user)
    return MessageResponse(message="Logged out from all devices.")


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)):
    """Who am I, what can I do, and which dashboard should the frontend show?"""
    data = UserOut.model_validate(user).model_dump()
    return MeResponse(
        **data,
        permissions=sorted(p.value for p in permissions_for(user.role)),
        dashboards=ROLE_DASHBOARDS[user.role],
    )


@router.patch("/me", response_model=MeResponse)
def update_me(
    body: MyPreferencesUpdate, user: User = Depends(get_current_active_user), db: Session = Depends(get_db)
):
    """Users can change their own display time zone (IANA name, e.g. Africa/Cairo)."""
    user = user_service.update_own_preferences(db, user, timezone=body.timezone)
    return me(user)


@router.post("/change-password", response_model=TokenResponse)
def change_password(
    body: ChangePasswordRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Returns fresh tokens: all other sessions are logged out."""
    return auth_service.change_password(db, user, body.current_password, body.new_password)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    auth_service.request_password_reset(db, body.email)
    return MessageResponse(message="If this email is registered, a reset link has been sent.")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    auth_service.confirm_password_reset(db, body.token, body.new_password)
    return MessageResponse(message="Password updated. You can log in now.")
