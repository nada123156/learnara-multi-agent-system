from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.auth.roles import Role
from app.core.database import Base
from app.core.security import utcnow


class User(Base):
    """Who the person is inside Learnara: profile + role. NO secrets in this table.

    Login secrets live in `UserCredential`, so the credential system can later be replaced by a
    managed identity provider (decision: "user profiles separated from authentication credentials")
    without touching roles, guardian links, teacher/student profiles or any foreign key to users.id.

    Teacher/Student/Guardian detail profiles (Persons 4 and 5) should point at `users.id`.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)  # stored lowercase
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(
        SAEnum(Role, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]),
        index=True,
    )
    # IANA name (e.g. "Africa/Cairo"). Instants are stored in UTC; this is only for display.
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    is_active: Mapped[bool] = mapped_column(default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    credential: Mapped[Optional["UserCredential"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="joined"
    )

    @property
    def must_change_password(self) -> bool:
        """Read-only convenience for API responses. Write it through `user.credential`."""
        return bool(self.credential and self.credential.must_change_password)


class UserCredential(Base):
    """Local username/password login data. Replaceable by an external identity provider."""

    __tablename__ = "user_credentials"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(default=False)

    # Bumping this number instantly invalidates every access token issued before.
    token_version: Mapped[int] = mapped_column(default=0)

    failed_login_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    user: Mapped["User"] = relationship(back_populates="credential")
