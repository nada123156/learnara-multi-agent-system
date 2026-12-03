"""Tests that talk to the real test database."""

from sqlalchemy import make_url, text
from sqlalchemy.orm import Session

from app.core.config import settings


def test_tests_never_use_the_development_database(db_session: Session) -> None:
    """Safety check: tests may delete data, so they must run on the separate test database."""
    connected_to = db_session.execute(text("SELECT current_database()")).scalar_one()
    development_database = make_url(settings.database_url).database

    assert connected_to != development_database


def test_database_round_trip(db_session: Session) -> None:
    """We can send a query to PostgreSQL and read the answer back."""
    assert db_session.execute(text("SELECT 1 + 1")).scalar_one() == 2


def test_database_connection_uses_utc(db_session: Session) -> None:
    """Every connection runs in UTC (decision C-TZ1: store timestamps in UTC)."""
    assert db_session.execute(text("SHOW timezone")).scalar_one() == "UTC"
