"""Tests for GET /health."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import get_db_session
from app.main import app


def test_health_returns_ok_when_database_is_reachable(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


class UnreachableDatabaseSession:
    """A stand-in for a real Session that always fails, like a database that is down."""

    def execute(self, *args, **kwargs):
        raise SQLAlchemyError("could not connect to server: secret-host:5432")

    def close(self) -> None:
        pass


def test_health_returns_503_without_leaking_details_when_database_is_down() -> None:
    app.dependency_overrides[get_db_session] = lambda: UnreachableDatabaseSession()
    try:
        response = TestClient(app).get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "unavailable"}
    # The internal error message must never reach the caller.
    assert "secret-host" not in response.text
