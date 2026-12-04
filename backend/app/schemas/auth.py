from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.auth.roles import Role
from app.core.security import PASSWORD_MAX_LENGTH, password_policy_errors


def _check_new_password(value: str) -> str:
    errors = password_policy_errors(value)
    if errors:
        raise ValueError(" ".join(errors))
    return value


def _check_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ValueError("Unknown time zone. Use an IANA name such as Africa/Cairo or America/New_York.")
    return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access token lifetime in seconds
    must_change_password: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, max_length=512)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)
    new_password: str

    _validate_new = field_validator("new_password")(_check_new_password)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    new_password: str

    _validate_new = field_validator("new_password")(_check_new_password)


class MessageResponse(BaseModel):
    message: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: Role
    timezone: str
    is_active: bool
    must_change_password: bool
    created_at: datetime
    last_login_at: datetime | None = None


class MeResponse(UserOut):
    permissions: list[str]
    dashboards: list[str]


# ------------------------------------------------------------- admin: users


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=255)
    role: Role
    timezone: str = "UTC"
    # Optional: if omitted a temporary password is generated and returned ONCE.
    password: str | None = None

    _validate_timezone = field_validator("timezone")(_check_timezone)

    @field_validator("password")
    @classmethod
    def _validate_password(cls, value):
        return value if value is None else _check_new_password(value)


class UserCreatedResponse(BaseModel):
    user: UserOut
    temporary_password: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: Role | None = None
    is_active: bool | None = None
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def _validate_timezone(cls, value):
        return value if value is None else _check_timezone(value)


class MyPreferencesUpdate(BaseModel):
    timezone: str

    _validate_timezone = field_validator("timezone")(_check_timezone)


class TemporaryPasswordResponse(BaseModel):
    temporary_password: str


class GuardianLinkCreate(BaseModel):
    student_id: int = Field(gt=0)
    relationship_label: str | None = Field(default=None, max_length=50)


class GuardianLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    guardian_user_id: int
    student_id: int
    relationship_label: str | None = None
