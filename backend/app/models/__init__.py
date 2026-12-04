"""Import every model here so Base.metadata (and Alembic autogenerate) can see all tables.

Each team member: add your own model imports below.
"""
from app.models.auth_token import PasswordResetToken, RefreshToken  # noqa: F401
from app.models.guardian_link import GuardianStudentLink  # noqa: F401
from app.models.user import User, UserCredential  # noqa: F401
