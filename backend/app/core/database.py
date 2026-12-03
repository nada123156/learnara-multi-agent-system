"""Database connection setup (SQLAlchemy 2.x, synchronous).

Three things live here:

- `engine`: manages a pool of connections to PostgreSQL.
- `SessionLocal`: a factory that creates a Session (one unit of database work).
- `Base`: the parent class for all future database tables (models).

And one FastAPI dependency, `get_db_session`, which gives each HTTP request its
own Session and always closes it afterwards.
"""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


def build_engine(database_url: str) -> Engine:
    """Create an engine for the given database URL.

    Every connection is set to the UTC time zone, because the project rule is:
    store all timestamps in UTC and convert only when displaying (decision C-TZ1).
    """
    return create_engine(
        database_url,
        # Checks a pooled connection is still alive before using it.
        pool_pre_ping=True,
        connect_args={"options": "-c timezone=utc"},
    )


engine = build_engine(settings.database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all database models. No models exist yet (Task 1.1)."""


def get_db_session() -> Iterator[Session]:
    """FastAPI dependency: open a Session for one request, then close it."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
