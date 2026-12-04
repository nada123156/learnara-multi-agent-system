"""Single place where auth/account code reports sensitive actions.

TODO(Person 9): replace the body with a write to the real `audit_logs` table. Every call site
already passes who did what to whom, so nothing else needs to change.
Never put passwords, tokens or reset links in `details`.
"""
import logging

logger = logging.getLogger("learnara.audit")


def record_audit(
    action: str,
    *,
    actor_id: int | None,
    target_user_id: int | None = None,
    details: dict | None = None,
) -> None:
    logger.info(
        "AUDIT action=%s actor=%s target=%s details=%s", action, actor_id, target_user_id, details or {}
    )
