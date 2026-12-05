"""Admin user management, role protection, guardian links and student data isolation."""
from fastapi import APIRouter, Depends

from app.auth.access import register_own_student_provider, register_teacher_student_provider
from app.auth.deps import require_permissions, require_roles, require_student_access
from app.auth.permissions import Permission
from app.auth.roles import Role
from app.main import app

API = "/api/v1"

# ---- tiny routes used only by these tests, to exercise the dependencies other teams will use
_router = APIRouter(prefix="/_test")


@_router.get("/admin-only")
def _admin_only(user=Depends(require_roles(Role.ADMIN))):
    return {"ok": True}


@_router.get("/finance")
def _finance(user=Depends(require_permissions(Permission.FINANCE_READ_ALL))):
    return {"ok": True}


@_router.get("/students/{student_id}")
def _student(student_id: int, user=Depends(require_student_access)):
    return {"student_id": student_id, "viewer": user.id}


app.include_router(_router)


# ----------------------------------------------------------- role protection


def test_endpoints_reject_anonymous_users(client):
    for path in ("/users", "/guardians/me/students"):
        assert client.get(API + path).status_code == 401
    assert client.get("/_test/admin-only").status_code == 401


def test_non_admins_cannot_use_admin_endpoints(client, make_user, auth_headers):
    for role in (Role.TEACHER, Role.GUARDIAN, Role.STUDENT):
        headers = auth_headers(make_user(role))
        assert client.get(f"{API}/users", headers=headers).status_code == 403
        assert client.post(f"{API}/users", headers=headers, json={}).status_code in (403, 422)
        assert client.get("/_test/admin-only", headers=headers).status_code == 403
        assert client.get("/_test/finance", headers=headers).status_code == 403


def test_admin_passes_role_and_permission_checks(client, make_user, auth_headers):
    headers = auth_headers(make_user(Role.ADMIN))
    assert client.get("/_test/admin-only", headers=headers).status_code == 200
    assert client.get("/_test/finance", headers=headers).status_code == 200


# --------------------------------------------------------------- user admin


def test_admin_creates_user_with_temporary_password(client, make_user, auth_headers, login):
    headers = auth_headers(make_user(Role.ADMIN))
    response = client.post(
        f"{API}/users",
        headers=headers,
        json={"email": "New.Teacher@Example.com", "full_name": "New Teacher", "role": "teacher"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "new.teacher@example.com"
    assert body["user"]["role"] == "teacher"
    assert "password_hash" not in body["user"]
    temp = body["temporary_password"]
    assert temp

    first_login = login("new.teacher@example.com", temp)
    assert first_login.status_code == 200
    assert first_login.json()["must_change_password"] is True


def test_duplicate_email_and_weak_password_rejected(client, make_user, auth_headers):
    headers = auth_headers(make_user(Role.ADMIN))
    make_user(Role.TEACHER, email="taken@example.com")
    duplicate = client.post(
        f"{API}/users", headers=headers, json={"email": "TAKEN@example.com", "full_name": "X", "role": "teacher"}
    )
    assert duplicate.status_code == 409
    weak = client.post(
        f"{API}/users",
        headers=headers,
        json={"email": "a@example.com", "full_name": "A", "role": "guardian", "password": "weak"},
    )
    assert weak.status_code == 422


def test_list_users_filters_by_role(client, make_user, auth_headers):
    headers = auth_headers(make_user(Role.ADMIN))
    make_user(Role.TEACHER)
    make_user(Role.TEACHER)
    make_user(Role.GUARDIAN)
    teachers = client.get(f"{API}/users", headers=headers, params={"role": "teacher"}).json()
    assert len(teachers) == 2 and all(u["role"] == "teacher" for u in teachers)


def test_admin_cannot_change_own_role_or_deactivate_self(client, make_user, auth_headers):
    admin = make_user(Role.ADMIN)
    headers = auth_headers(admin)
    assert client.patch(f"{API}/users/{admin.id}", headers=headers, json={"is_active": False}).status_code == 400
    assert client.patch(f"{API}/users/{admin.id}", headers=headers, json={"role": "teacher"}).status_code == 400
    assert client.patch(f"{API}/users/{admin.id}", headers=headers, json={"full_name": "New Name"}).status_code == 200


def test_changing_role_or_deactivating_kills_existing_sessions(client, make_user, auth_headers, login):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    teacher = make_user(Role.TEACHER)
    teacher_headers = auth_headers(teacher)
    assert client.get(f"{API}/auth/me", headers=teacher_headers).status_code == 200

    assert client.patch(f"{API}/users/{teacher.id}", headers=admin_headers, json={"role": "guardian"}).status_code == 200
    assert client.get(f"{API}/auth/me", headers=teacher_headers).status_code == 401  # old token carried the old role

    guardian_headers = auth_headers(teacher)
    assert client.get(f"{API}/auth/me", headers=guardian_headers).json()["role"] == "guardian"

    assert client.patch(f"{API}/users/{teacher.id}", headers=admin_headers, json={"is_active": False}).status_code == 200
    assert client.get(f"{API}/auth/me", headers=guardian_headers).status_code == 401
    assert login(teacher).status_code == 403


def test_admin_reset_password(client, make_user, auth_headers, login):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    user = make_user(Role.GUARDIAN)
    session = login(user).json()

    temp = client.post(f"{API}/users/{user.id}/reset-password", headers=admin_headers).json()["temporary_password"]
    assert login(user, "Passw0rd123").status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {session['access_token']}"}).status_code == 401
    again = login(user, temp)
    assert again.status_code == 200 and again.json()["must_change_password"] is True


# ----------------------------------------------------------- guardian links


def test_guardian_with_siblings(client, make_user, auth_headers):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    guardian = make_user(Role.GUARDIAN)
    url = f"{API}/guardians/{guardian.id}/students"

    assert client.post(url, headers=admin_headers, json={"student_id": 1, "relationship_label": "mother"}).status_code == 201
    assert client.post(url, headers=admin_headers, json={"student_id": 2}).status_code == 201
    assert client.post(url, headers=admin_headers, json={"student_id": 2}).status_code == 409  # duplicate

    mine = client.get(f"{API}/guardians/me/students", headers=auth_headers(guardian)).json()
    assert [link["student_id"] for link in mine] == [1, 2]

    assert client.delete(f"{url}/1", headers=admin_headers).status_code == 204
    assert client.delete(f"{url}/1", headers=admin_headers).status_code == 404
    mine = client.get(f"{API}/guardians/me/students", headers=auth_headers(guardian)).json()
    assert [link["student_id"] for link in mine] == [2]


def test_only_guardians_can_be_linked_and_only_admin_manages_links(client, make_user, auth_headers):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    teacher = make_user(Role.TEACHER)
    guardian = make_user(Role.GUARDIAN)

    not_a_guardian = client.post(f"{API}/guardians/{teacher.id}/students", headers=admin_headers, json={"student_id": 1})
    assert not_a_guardian.status_code == 404

    own_headers = auth_headers(guardian)
    forbidden = client.post(f"{API}/guardians/{guardian.id}/students", headers=own_headers, json={"student_id": 1})
    assert forbidden.status_code == 403  # a guardian cannot link themselves to someone else's child
    assert client.get(f"{API}/guardians/me/students", headers=auth_headers(teacher)).status_code == 403


# -------------------------------------------------------- data isolation


def test_guardian_only_sees_linked_students(client, make_user, auth_headers):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    mother = make_user(Role.GUARDIAN)
    other = make_user(Role.GUARDIAN)
    for student_id in (1, 2):
        client.post(f"{API}/guardians/{mother.id}/students", headers=admin_headers, json={"student_id": student_id})
    client.post(f"{API}/guardians/{other.id}/students", headers=admin_headers, json={"student_id": 3})

    mother_headers, other_headers = auth_headers(mother), auth_headers(other)
    assert client.get("/_test/students/1", headers=mother_headers).status_code == 200
    assert client.get("/_test/students/2", headers=mother_headers).status_code == 200
    assert client.get("/_test/students/3", headers=mother_headers).status_code == 404
    assert client.get("/_test/students/1", headers=other_headers).status_code == 404
    assert client.get("/_test/students/3", headers=other_headers).status_code == 200


def test_admin_sees_every_student(client, make_user, auth_headers):
    headers = auth_headers(make_user(Role.ADMIN))
    assert client.get("/_test/students/999", headers=headers).status_code == 200


def test_students_and_teachers_have_no_access_until_providers_are_registered(client, make_user, auth_headers):
    for role in (Role.STUDENT, Role.TEACHER):
        assert client.get("/_test/students/1", headers=auth_headers(make_user(role))).status_code == 404


def test_adult_student_only_sees_themselves(client, make_user, auth_headers):
    student = make_user(Role.STUDENT)
    register_own_student_provider(lambda db, user: {10} if user.id == student.id else set())
    headers = auth_headers(student)
    assert client.get("/_test/students/10", headers=headers).status_code == 200
    assert client.get("/_test/students/11", headers=headers).status_code == 404


def test_teacher_only_sees_assigned_students(client, make_user, auth_headers):
    teacher = make_user(Role.TEACHER)
    register_teacher_student_provider(lambda db, user: {5, 6})
    headers = auth_headers(teacher)
    assert client.get("/_test/students/5", headers=headers).status_code == 200
    assert client.get("/_test/students/7", headers=headers).status_code == 404


# ------------------------------------------------- time zones, identity split, audit


def test_timezone_is_validated_and_users_can_change_their_own(client, make_user, auth_headers):
    admin_headers = auth_headers(make_user(Role.ADMIN))
    bad = client.post(
        f"{API}/users",
        headers=admin_headers,
        json={"email": "tz@example.com", "full_name": "T", "role": "teacher", "timezone": "Mars/Base"},
    )
    assert bad.status_code == 422
    good = client.post(
        f"{API}/users",
        headers=admin_headers,
        json={"email": "tz@example.com", "full_name": "T", "role": "teacher", "timezone": "America/New_York"},
    )
    assert good.status_code == 201 and good.json()["user"]["timezone"] == "America/New_York"

    default = make_user(Role.GUARDIAN)
    headers = auth_headers(default)
    assert client.get(f"{API}/auth/me", headers=headers).json()["timezone"] == "UTC"
    changed = client.patch(f"{API}/auth/me", headers=headers, json={"timezone": "Africa/Cairo"})
    assert changed.status_code == 200 and changed.json()["timezone"] == "Africa/Cairo"
    assert client.patch(f"{API}/auth/me", headers=headers, json={"timezone": "nope"}).status_code == 422


def test_login_secrets_live_outside_the_users_table(db, make_user):
    from app.models.user import User, UserCredential

    secret_columns = {"password_hash", "token_version", "failed_login_attempts", "locked_until"}
    assert not secret_columns & set(User.__table__.columns.keys())
    assert secret_columns <= set(UserCredential.__table__.columns.keys())

    user = make_user(Role.TEACHER)
    assert user.credential is not None and user.credential.password_hash.startswith("scrypt$")


def test_sensitive_actions_are_audited_without_secrets(client, make_user, auth_headers, caplog):
    import logging

    caplog.set_level(logging.INFO, logger="learnara.audit")
    admin_headers = auth_headers(make_user(Role.ADMIN))
    created = client.post(
        f"{API}/users", headers=admin_headers, json={"email": "aud@example.com", "full_name": "A", "role": "guardian"}
    ).json()
    client.post(f"{API}/users/{created['user']['id']}/reset-password", headers=admin_headers)

    text = caplog.text
    assert "action=user.created" in text and "action=user.password_reset_by_admin" in text
    assert created["temporary_password"] not in text
