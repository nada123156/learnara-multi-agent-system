"""Login, token refresh, logout and password management (local credentials)."""
import logging
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    as_utc,
    create_access_token,
    dummy_password_hash,
    generate_opaque_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.models.auth_token import PasswordResetToken, RefreshToken
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.services.auth import notifier
from app.services.auth.audit_hook import record_audit

logger = logging.getLogger(__name__)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


INVALID_CREDENTIALS = "Invalid email or password."


# ----------------------------------------------------------------- tokens


def revoke_all_refresh_tokens(db: Session, user_id: int, reason: str = "security") -> None:
    """Does not commit; the caller commits."""
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow(), revoked_reason=reason)
    )


def invalidate_all_sessions(db: Session, user: User) -> None:
    """Kill every access token (token_version) and every refresh token. Does not commit."""
    if user.credential is not None:
        user.credential.token_version += 1
    revoke_all_refresh_tokens(db, user.id)


def issue_tokens(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    token_version = user.credential.token_version if user.credential else 0
    refresh_raw = generate_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_raw),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()
    return TokenResponse(
        access_token=create_access_token(user_id=user.id, role=user.role.value, token_version=token_version),
        refresh_token=refresh_raw,
        expires_in=settings.access_token_expire_minutes * 60,
        must_change_password=user.must_change_password,
    )


# ------------------------------------------------------------------ login


def authenticate(db: Session, email: str, password: str) -> User:
    settings = get_settings()
    now = utcnow()
    user = db.scalar(select(User).where(User.email == normalize_email(email)))
    credential = user.credential if user is not None else None

    if user is None or credential is None:
        verify_password(password, dummy_password_hash())  # same cost as a real check
        raise _unauthorized(INVALID_CREDENTIALS)

    locked_until = as_utc(credential.locked_until)
    if locked_until is not None and locked_until > now:
        retry_after = int((locked_until - now).total_seconds()) + 1
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed login attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    if not verify_password(password, credential.password_hash):
        credential.failed_login_attempts += 1
        locked_now = credential.failed_login_attempts >= settings.max_failed_logins
        if locked_now:
            credential.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            credential.failed_login_attempts = 0
        db.commit()
        if locked_now:
            record_audit("auth.account_locked", actor_id=None, target_user_id=user.id)
        raise _unauthorized(INVALID_CREDENTIALS)

    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled. Contact the academy.")

    credential.failed_login_attempts = 0
    credential.locked_until = None
    user.last_login_at = now
    db.commit()
    return user


def login(db: Session, email: str, password: str) -> TokenResponse:
    return issue_tokens(db, authenticate(db, email, password))


# ---------------------------------------------------------------- refresh


def refresh(db: Session, raw_refresh_token: str) -> TokenResponse:
    now = utcnow()
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token)))
    if token is None:
        raise _unauthorized("Invalid refresh token.")

    if token.revoked_at is not None:
        if token.revoked_reason == "rotated":
            # An already-used token came back: it was probably stolen. Kill the whole session family.
            revoke_all_refresh_tokens(db, token.user_id)
            db.commit()
            logger.warning("Refresh token reuse detected for user id=%s; all sessions revoked.", token.user_id)
            record_audit("auth.refresh_token_reuse", actor_id=None, target_user_id=token.user_id)
        raise _unauthorized("Invalid refresh token.")

    if as_utc(token.expires_at) <= now:
        raise _unauthorized("Refresh token expired.")

    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Invalid refresh token.")

    token.revoked_at = now
    token.revoked_reason = "rotated"
    return issue_tokens(db, user)  # commits both changes together


# ----------------------------------------------------------------- logout


def logout(db: Session, raw_refresh_token: str | None) -> None:
    """Idempotent: unknown/already-revoked tokens are ignored."""
    if not raw_refresh_token:
        return
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token)))
    if token is not None and token.revoked_at is None:
        token.revoked_at = utcnow()
        token.revoked_reason = "logout"
        db.commit()


def logout_all(db: Session, user: User) -> None:
    invalidate_all_sessions(db, user)
    db.commit()


# --------------------------------------------------------------- passwords


def change_password(db: Session, user: User, current_password: str, new_password: str) -> TokenResponse:
    credential = user.credential
    if credential is None or not verify_password(current_password, credential.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    if verify_password(new_password, credential.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be different from the current one.")

    credential.password_hash = hash_password(new_password)
    credential.password_changed_at = utcnow()
    credential.must_change_password = False
    invalidate_all_sessions(db, user)
    db.commit()
    record_audit("auth.password_changed", actor_id=user.id, target_user_id=user.id)
    return issue_tokens(db, user)  # keep this device logged in; every other session is gone


def request_password_reset(db: Session, email: str) -> None:
    """Always returns silently so the endpoint never reveals whether an email is registered."""
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == normalize_email(email)))
    if user is None or not user.is_active or user.credential is None:
        return

    now = utcnow()
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)  # older links stop working
    )
    raw = generate_opaque_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
        )
    )
    db.commit()
    try:
        notifier.send_password_reset_email(user, raw)
    except Exception:  # never let an email failure change the response
        logger.exception("Failed to send password reset email for user id=%s", user.id)


def confirm_password_reset(db: Session, raw_token: str, new_password: str) -> None:
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token.")
    token = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(raw_token)))
    if token is None or token.used_at is not None or as_utc(token.expires_at) <= utcnow():
        raise invalid
    user = db.get(User, token.user_id)
    if user is None or not user.is_active or user.credential is None:
        raise invalid

    credential = user.credential
    token.used_at = utcnow()
    credential.password_hash = hash_password(new_password)
    credential.password_changed_at = utcnow()
    credential.must_change_password = False
    credential.failed_login_attempts = 0
    credential.locked_until = None
    invalidate_all_sessions(db, user)
    db.commit()
    record_audit("auth.password_reset_completed", actor_id=user.id, target_user_id=user.id)
