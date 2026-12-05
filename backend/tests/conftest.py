import itertools
import os

# Must be set before the app is imported (settings are cached on first use).
os.environ["APP_ENV"] = "test"
os.environ["MAX_FAILED_LOGINS"] = "3"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.auth import access
from app.auth.roles import Role
from app.core.database import Base, get_db
from app.main import app
from app.services.auth import user_service

PASSWORD = "Passw0rd123"
_counter = itertools.count(1)


@pytest.fixture()
def db_engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db(db_engine):
    Session = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)
    with Session() as session:
        yield session


@pytest.fixture()
def client(db_engine):
    Session = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        session = Session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _reset_access_providers():
    access.reset_providers()
    yield
    access.reset_providers()


@pytest.fixture()
def make_user(db):
    def _make(role=Role.TEACHER, email=None, password=PASSWORD, must_change=False, active=True):
        email = email or f"{role.value}{next(_counter)}@example.com"
        user, _ = user_service.create_user(
            db, email=email, full_name=f"{role.value} user", role=role, password=password
        )
        user.credential.must_change_password = must_change
        user.is_active = active
        db.commit()
        return user

    return _make


@pytest.fixture()
def login(client):
    def _login(user, password=PASSWORD):
        email = user if isinstance(user, str) else user.email
        return client.post("/api/v1/auth/login", json={"email": email, "password": password})

    return _login


@pytest.fixture()
def auth_headers(login):
    def _headers(user, password=PASSWORD):
        response = login(user, password)
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _headers
