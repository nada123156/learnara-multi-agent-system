# System Architecture

Status labels follow `13-decisions-log.md`. This document describes **what exists now**
and **what is planned**, and keeps them clearly apart.

## What exists now (after Task 1.1)

```
Browser / curl ──HTTP──► FastAPI app (backend/app/main.py)
                              │  GET /health
                              ▼
                    SQLAlchemy engine (app/core/database.py)
                              │  every connection runs in UTC
                              ▼
                         PostgreSQL 16
```

- **Configuration** — `app/core/config.py` reads environment variables (or `backend/.env`).
  `DATABASE_URL` is required; the app refuses to start without it.
- **Database access** — `app/core/database.py` creates one engine (connection pool) and a
  `get_db_session` FastAPI dependency that opens one Session per request and always closes it.
  `Base` is the parent class for future tables; there are no tables yet.
- **Migrations** — Alembic, in `backend/migrations/`. Revision `0001` is an empty baseline.
- **Tests** — pytest, against a separate `learnara_test` database. Tests replace the app's
  database dependency so they can never touch development data.
- **CI** — GitHub Actions runs lint, format check, migrations and tests on a fresh
  PostgreSQL 16 container for every pull request.

## Planned architecture (PROPOSED P-1, pending approval)

A **modular monolith**: one Python codebase, run as two processes, sharing one database.

| Process | Job |
|---|---|
| API (FastAPI) | Handles requests from the dashboards |
| Worker (Phase 1, Task 1.5) | Timed jobs: reminders, expiries, retries, outbox delivery |

Planned business areas: identity & access, people (teachers, students, guardians),
scheduling, attendance, reports, rescheduling, leave, finance, notifications,
exceptions (Admin review queue), audit.

**How these are arranged in folders is OPEN (O-18).** The repository already contains a
layer-based skeleton (`agents/`, `services/`, `models/`, `schemas/`, `messaging/`,
`integrations/`). The alternative is one folder per business area. This is decided
before Task 1.3, which creates the first real tables.

## Principles (CONFIRMED)

- Deterministic code owns business decisions; AI may only assist (C-T4).
- Timestamps stored in UTC; displayed in each user's time zone; monthly close in Cairo time (C-TZ1–3).
- Authorization is enforced on the server for every protected operation.
