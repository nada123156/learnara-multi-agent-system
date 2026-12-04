# Accounts, Authentication & Permissions (Person 2)

## Status of decisions this module depends on (from the Decision Register, 3 Dec 2026)
| Item | Status | What the code does |
|---|---|---|
| Minor has no login; guardian owns the account; one guardian -> many children | CONFIRMED | `guardian_student_links`; child records stay separate per student id |
| Adult learner has own account + student profile | CONFIRMED | role `student` |
| Teacher sees only assigned students/lessons | CONFIRMED | `register_teacher_student_provider` (Person 5); denied until registered |
| Profiles separated from authentication credentials | CONFIRMED | `users` (profile/role) vs `user_credentials` (password, lockout, token version) |
| Managed auth provider is the preferred direction, provider not chosen | CONFIRMED direction / OPEN provider | Local auth is the interim implementation ("independent initial authentication", PROPOSED). To switch: replace `auth_service` + `get_current_user`; `users`, roles, permissions and links stay |
| Timestamps UTC, display in user's IANA time zone | CONFIRMED | `users.timezone` (default `UTC`), validated, user can change own via `PATCH /auth/me` |
| Audit log for sensitive admin actions | Required | every sensitive action calls `record_audit(...)` (currently logs; Person 9 stores it) |
| Separate Admin permissions (operations / teacher mgmt / attendance exceptions / finance) | **OPEN** | One `admin` role with every permission. Permissions are already granular, so splitting later is a change in `permissions.py` only |
| MFA / security requirements, email provider, retention | **OPEN** | Not implemented |
| Which user's time zone is used when a lesson is created | **OPEN** (Person 6) | not decided here |

## Roles
| Role | Who | Notes |
|---|---|---|
| `admin` | Academy staff | Can do everything |
| `teacher` | Teachers | Only their assigned students / own data |
| `guardian` | Parents | One guardian -> many students (siblings) |
| `student` | **Adult** students only | Children have no login; their guardian acts for them |

There is **no public sign-up**. Admin creates accounts (e.g. when a trial request is converted).
New accounts get a temporary password and must change it at first login.

## Login flow
1. `POST /api/v1/auth/login` `{email, password}` -> `{access_token, refresh_token, expires_in, must_change_password}`
2. Send `Authorization: Bearer <access_token>` on every request. Access tokens live 15 minutes.
3. When it expires: `POST /api/v1/auth/refresh` `{refresh_token}` -> new pair (the old refresh token is used up).
4. `POST /api/v1/auth/logout` `{refresh_token}` or `POST /api/v1/auth/logout-all`.
5. `GET /api/v1/auth/me` -> role, permissions list and dashboard name (use it to decide which dashboard to show).

If `must_change_password` is true, call `POST /api/v1/auth/change-password` first; all other endpoints answer 403 until then.

## Endpoints
| Method | Path | Who |
|---|---|---|
| POST | `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/forgot-password`, `/auth/reset-password` | anyone |
| GET / PATCH | `/auth/me` (PATCH = change own time zone) | logged in |
| POST | `/auth/change-password`, `/auth/logout-all` | logged in |
| POST/GET/PATCH | `/users`, `/users/{id}` | admin |
| POST | `/users/{id}/reset-password` | admin |
| GET/POST/DELETE | `/guardians/{id}/students[/{student_id}]` | admin |
| GET | `/guardians/me/students` | guardian |

All paths are under `/api/v1`.

## Security rules implemented
- Passwords hashed with scrypt (random salt). Policy: 8-128 chars, at least one letter and one digit.
- Wrong password and unknown email give the **same** 401 message. 5 failed logins lock the account for 15 minutes (429).
- Refresh tokens are stored hashed, rotated on every use. Re-using an old one revokes the whole session.
- Changing/resetting a password, changing a role, or deactivating a user instantly kills all their tokens (`token_version`).
- Password reset: single-use link, 30 minutes, never reveals whether an email exists.
- Admin cannot change their own role/active status.
- Role always comes from the database, never from the token.

## How other modules protect their endpoints
```python
from fastapi import Depends
from app.auth.deps import get_current_active_user, require_roles, require_permissions, require_student_access
from app.auth.permissions import Permission
from app.auth.roles import Role

@router.get("/admin/stats")
def stats(user=Depends(require_roles(Role.ADMIN))): ...

@router.post("/lessons/{lesson_id}/report")
def write_report(lesson_id: int, user=Depends(require_permissions(Permission.REPORTS_WRITE))): ...

# Data isolation: path parameter MUST be called student_id. Returns 404 if not allowed.
@router.get("/students/{student_id}/lessons")
def student_lessons(student_id: int, user=Depends(require_student_access)): ...

# For list endpoints filter by what the user may see (None means "everything", i.e. Admin):
from app.auth.access import accessible_student_ids
ids = accessible_student_ids(db, user)
if ids is not None:
    query = query.filter(Student.id.in_(ids))
```
Adding a new permission: add it to `Permission` and to the roles that need it in `app/auth/permissions.py`.

## Hand-off points for other people
- **Person 1:** replace `app/core/database.py` / `app/core/config.py` with the real ones (keep the names `Base`, `get_db`, `get_settings`). Tables: `users`, `user_credentials`, `refresh_tokens`, `password_reset_tokens`, `guardian_student_links` -> create the Alembic migration.
- **Person 4:** call `register_own_student_provider(...)` (adult student -> own student id) and add the `students.id` foreign key on `guardian_student_links.student_id` + validate the id in `guardian_service.link_student`.
- **Person 5:** call `register_teacher_student_provider(...)` (ids of students assigned to a teacher). Until then teachers cannot open any student.
- **Person 8:** implement `send_password_reset_email` in `app/services/auth/notifier.py`.
- **Person 9:** audit-log sensitive actions (user created/deactivated/role changed, password reset by admin).
- **Frontend:** the reset link should open a page that calls `/auth/reset-password` with the token.
