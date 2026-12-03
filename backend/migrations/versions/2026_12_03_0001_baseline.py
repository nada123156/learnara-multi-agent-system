"""baseline

The starting point of the database history. It creates no tables on purpose:
Task 1.1 only proves that migrations can run. Real tables arrive in later tasks,
each as its own migration that builds on this one.

Revision ID: 0001
Revises:
Create Date: 2026-12-03
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
