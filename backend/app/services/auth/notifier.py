"""Hook for sending account emails.

TODO(Person 8): replace the body of `send_password_reset_email` with the real Email
Notification service. The auth code only calls this function, so nothing else changes.
"""
import logging

from app.core.config import get_settings
from app.models.user import User

logger = logging.getLogger(__name__)


def send_password_reset_email(user: User, token: str) -> None:
    if get_settings().is_development:
        # Development only: print the token so you can test the flow without an email provider.
        logger.warning("PASSWORD RESET for %s -> token: %s", user.email, token)
    else:  # pragma: no cover
        logger.info("Password reset requested for user id=%s (email sending not configured yet).", user.id)
