from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


class GuardianStudentLink(Base):
    """A Guardian can be linked to many students (siblings), and each link is independent."""

    __tablename__ = "guardian_student_links"
    __table_args__ = (UniqueConstraint("guardian_user_id", "student_id", name="uq_guardian_student"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    guardian_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # TODO(Person 4): add ForeignKey("students.id") once the Student profile table exists.
    student_id: Mapped[int] = mapped_column(index=True)
    relationship_label: Mapped[str | None] = mapped_column(String(50), default=None)  # e.g. "mother"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
