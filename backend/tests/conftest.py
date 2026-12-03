"""Shared pytest setup ("fixtures") available to every test file.

A fixture is a function pytest runs for you and passes into a test that asks
for it by name, e.g. `def test_x(client): ...`.

Key idea: tests must use the separate TEST database, never the development one.
We do that by replacing the app's `get_db_session` dependency with one that
opens sessions on the test database.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import build_engine, get_db_session
from app.main import app


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """One engine for the whole test run, connected to the test database."""
    if not settings.test_database_url:
        pytest.exit("TEST_DATABASE_URL is not set. Copy .env.example to backend/.env first.")
    engine = build_engine(settings.test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(test_engine: Engine) -> Iterator[Session]:
    """A fresh Session on the test database for one test."""
    session = sessionmaker(bind=test_engine)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(test_engine: Engine) -> Iterator[TestClient]:
    """An HTTP client that calls the app directly, using the test database."""
    test_sessions = sessionmaker(bind=test_engine)

    def get_test_db_session() -> Iterator[Session]:
        session = test_sessions()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db_session] = get_test_db_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
