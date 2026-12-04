from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.core.security import hash_token, utcnow
from app.models.auth_token import PasswordResetToken
from app.auth.roles import Role
from app.services.auth import notifier

API = "/api/v1/auth"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------ login


def test_login_success(make_user, login):
    user = make_user(Role.TEACHER)
    response = login(user)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"] and body["refresh_token"]
    assert body["must_change_password"] is False


def test_login_email_is_case_insensitive(make_user, login):
    user = make_user(Role.TEACHER, email="Mixed.Case@example.com")
    assert login("MIXED.case@EXAMPLE.com").status_code == 200


def test_wrong_password_and_unknown_email_look_identical(make_user, login):
    user = make_user()
    wrong = login(user, "Wrong-pass1")
    unknown = login("nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_account_locks_after_repeated_failures(make_user, login):
    user = make_user()
    for _ in range(get_settings().max_failed_logins):
        assert login(user, "Wrong-pass1").status_code == 401
    locked = login(user)  # even the correct password is refused now
    assert locked.status_code == 429
    assert "Retry-After" in locked.headers


def test_inactive_user_cannot_login(make_user, login):
    user = make_user(active=False)
    assert login(user).status_code == 403


def test_protected_endpoint_requires_token(client):
    assert client.get(f"{API}/me").status_code == 401
    assert client.get(f"{API}/me", headers=bearer("not-a-jwt")).status_code == 401


def test_expired_access_token_rejected(client, make_user):
    user = make_user()
    s = get_settings()
    token = jwt.encode(
        {"sub": str(user.id), "iat": 1, "exp": 2, "type": "access", "tv": 0},
        s.jwt_secret_key,
        algorithm=s.jwt_algorithm,
    )
    assert client.get(f"{API}/me", headers=bearer(token)).status_code == 401


def test_me_returns_role_permissions_and_dashboard(client, make_user, auth_headers):
    for role in Role:
        user = make_user(role)
        body = client.get(f"{API}/me", headers=auth_headers(user)).json()
        assert body["role"] == role.value
        assert body["dashboards"] == [role.value]
        assert "notifications:read_own" in body["permissions"]
        assert ("users:manage" in body["permissions"]) == (role == Role.ADMIN)
        assert "password_hash" not in body


# ---------------------------------------------------------------- refresh


def test_refresh_rotates_tokens(client, make_user, login):
    first = login(make_user()).json()
    response = client.post(f"{API}/refresh", json={"refresh_token": first["refresh_token"]})
    assert response.status_code == 200
    second = response.json()
    assert second["refresh_token"] != first["refresh_token"]
    assert client.get(f"{API}/me", headers=bearer(second["access_token"])).status_code == 200


def test_reusing_a_rotated_refresh_token_revokes_the_whole_session(client, make_user, login):
    first = login(make_user()).json()
    second = client.post(f"{API}/refresh", json={"refresh_token": first["refresh_token"]}).json()
    # Attacker (or buggy client) replays the old token:
    assert client.post(f"{API}/refresh", json={"refresh_token": first["refresh_token"]}).status_code == 401
    # ...and the newest token is dead too:
    assert client.post(f"{API}/refresh", json={"refresh_token": second["refresh_token"]}).status_code == 401


def test_unknown_refresh_token_rejected(client):
    assert client.post(f"{API}/refresh", json={"refresh_token": "nope"}).status_code == 401


# ----------------------------------------------------------------- logout


def test_logout_revokes_refresh_token(client, make_user, login):
    tokens = login(make_user()).json()
    assert client.post(f"{API}/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 200
    assert client.post(f"{API}/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    # logging out twice, or with garbage, is harmless
    assert client.post(f"{API}/logout", json={"refresh_token": tokens["refresh_token"]}).status_code == 200
    assert client.post(f"{API}/logout", json={}).status_code == 200


def test_logout_all_kills_access_and_refresh_tokens(client, make_user, login):
    tokens = login(make_user()).json()
    assert client.post(f"{API}/logout-all", headers=bearer(tokens["access_token"])).status_code == 200
    assert client.get(f"{API}/me", headers=bearer(tokens["access_token"])).status_code == 401
    assert client.post(f"{API}/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401


# -------------------------------------------------------- change password


def test_change_password_flow(client, make_user, login):
    user = make_user()
    old = login(user).json()
    response = client.post(
        f"{API}/change-password",
        headers=bearer(old["access_token"]),
        json={"current_password": "Passw0rd123", "new_password": "NewPassw0rd456"},
    )
    assert response.status_code == 200
    new = response.json()

    assert client.get(f"{API}/me", headers=bearer(old["access_token"])).status_code == 401  # old session dead
    assert client.post(f"{API}/refresh", json={"refresh_token": old["refresh_token"]}).status_code == 401
    assert client.get(f"{API}/me", headers=bearer(new["access_token"])).status_code == 200
    assert login(user, "Passw0rd123").status_code == 401
    assert login(user, "NewPassw0rd456").status_code == 200


def test_change_password_validations(client, make_user, auth_headers):
    user = make_user()
    headers = auth_headers(user)
    url = f"{API}/change-password"
    wrong_current = client.post(url, headers=headers, json={"current_password": "Nope12345", "new_password": "NewPassw0rd456"})
    assert wrong_current.status_code == 400
    same = client.post(url, headers=headers, json={"current_password": "Passw0rd123", "new_password": "Passw0rd123"})
    assert same.status_code == 400
    weak = client.post(url, headers=headers, json={"current_password": "Passw0rd123", "new_password": "weak"})
    assert weak.status_code == 422


def test_must_change_password_blocks_everything_but_the_change(client, make_user, login):
    admin = make_user(Role.ADMIN, must_change=True)
    tokens = login(admin).json()
    assert tokens["must_change_password"] is True
    headers = bearer(tokens["access_token"])

    assert client.get(f"{API}/me", headers=headers).status_code == 200  # frontend needs this
    assert client.get("/api/v1/users", headers=headers).status_code == 403  # blocked

    changed = client.post(
        f"{API}/change-password",
        headers=headers,
        json={"current_password": "Passw0rd123", "new_password": "NewPassw0rd456"},
    ).json()
    assert changed["must_change_password"] is False
    assert client.get("/api/v1/users", headers=bearer(changed["access_token"])).status_code == 200


# --------------------------------------------------------- forgot / reset


def test_password_reset_flow(client, make_user, login, monkeypatch):
    sent = []
    monkeypatch.setattr(notifier, "send_password_reset_email", lambda user, token: sent.append((user.email, token)))
    user = make_user()
    session = login(user).json()

    response = client.post(f"{API}/forgot-password", json={"email": user.email})
    assert response.status_code == 200
    assert len(sent) == 1 and sent[0][0] == user.email
    token = sent[0][1]

    reset = client.post(f"{API}/reset-password", json={"token": token, "new_password": "BrandNew789"})
    assert reset.status_code == 200
    assert login(user, "BrandNew789").status_code == 200
    assert login(user, "Passw0rd123").status_code == 401
    assert client.get(f"{API}/me", headers=bearer(session["access_token"])).status_code == 401  # old session dead

    # single use
    again = client.post(f"{API}/reset-password", json={"token": token, "new_password": "Another1234"})
    assert again.status_code == 400


def test_forgot_password_does_not_reveal_unknown_emails(client, monkeypatch):
    sent = []
    monkeypatch.setattr(notifier, "send_password_reset_email", lambda user, token: sent.append(token))
    response = client.post(f"{API}/forgot-password", json={"email": "ghost@example.com"})
    assert response.status_code == 200
    assert sent == []


def test_new_reset_request_invalidates_the_previous_link(client, make_user, monkeypatch):
    sent = []
    monkeypatch.setattr(notifier, "send_password_reset_email", lambda user, token: sent.append(token))
    user = make_user()
    client.post(f"{API}/forgot-password", json={"email": user.email})
    client.post(f"{API}/forgot-password", json={"email": user.email})
    old, new = sent
    assert client.post(f"{API}/reset-password", json={"token": old, "new_password": "BrandNew789"}).status_code == 400
    assert client.post(f"{API}/reset-password", json={"token": new, "new_password": "BrandNew789"}).status_code == 200


def test_expired_reset_token_rejected(client, make_user, db, monkeypatch):
    sent = []
    monkeypatch.setattr(notifier, "send_password_reset_email", lambda user, token: sent.append(token))
    user = make_user()
    client.post(f"{API}/forgot-password", json={"email": user.email})
    row = db.query(PasswordResetToken).filter_by(token_hash=hash_token(sent[0])).one()
    row.expires_at = utcnow() - timedelta(minutes=1)
    db.commit()
    response = client.post(f"{API}/reset-password", json={"token": sent[0], "new_password": "BrandNew789"})
    assert response.status_code == 400


def test_email_failure_does_not_break_forgot_password(client, make_user, monkeypatch):
    def boom(user, token):
        raise RuntimeError("smtp down")

    monkeypatch.setattr(notifier, "send_password_reset_email", boom)
    user = make_user()
    assert client.post(f"{API}/forgot-password", json={"email": user.email}).status_code == 200
