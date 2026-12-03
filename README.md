# Learnara Intelligent Multi-Agent System

An automation-first operations system for the Learnara online academy: lessons and
recurring schedules, attendance, lesson reports, rescheduling and leave, teacher
earnings, and notifications. Business rules are deterministic code; AI may only
assist (see `docs/13-decisions-log.md`, C-T4).

## Project status

**Phase 1 — Foundation.** Task 1.1 (repository skeleton and developer environment) is
in place: the API starts, connects to PostgreSQL, runs migrations and tests, and CI
checks every pull request. **No business features exist yet.**

Planned capabilities (details and open questions in `docs/13-decisions-log.md`):

- Recurring lesson schedules for teachers, adult students and guardians' children.
- Lesson reminders, Join-click attendance evidence, and follow-up.
- Lesson reports required before a lesson is completed.
- Student/guardian-initiated rescheduling workflow and leave requests.
- Teacher earnings ledger with monthly close (Cairo time).
- Role-specific dashboards for Admin, Teacher, Adult Student and Guardian.

## Technology stack

| Purpose | Tool |
|---|---|
| Language | Python 3.12 |
| Web API framework | FastAPI |
| Database | PostgreSQL 16 |
| Talking to the database from Python | SQLAlchemy 2.x (+ psycopg 3 driver) |
| Database schema changes | Alembic |
| Settings from environment variables | pydantic-settings |
| Dependencies and virtual environment | uv |
| Tests | pytest |
| Linting and formatting | Ruff |
| Local database | Docker Compose |
| Automated checks | GitHub Actions |

## Getting started

You need: **Git**, **Docker** (Docker Desktop on Windows/macOS), and **uv**
(install: <https://docs.astral.sh/uv/getting-started/installation/>). uv installs the
right Python version for you.

```bash
# 1. Get the code
git clone https://github.com/nada123156/learnara-multi-agent-system.git
cd learnara-multi-agent-system

# 2. Start PostgreSQL in the background (first run downloads the image)
docker compose up -d
docker compose ps            # wait until STATUS shows "healthy"

# 3. Create your local settings file (never commit it)
cp .env.example backend/.env

# 4. Install Python and all dependencies into backend/.venv
cd backend
uv sync

# 5. Create/update the database tables
uv run alembic upgrade head

# 6. Run the tests
uv run pytest

# 7. Start the API (auto-reloads when you save a file)
uv run uvicorn app.main:app --reload
```

Then open <http://localhost:8000/health> — you should see
`{"status":"ok","database":"ok"}` — or the interactive API docs at
<http://localhost:8000/docs>.

### Everyday commands (run inside `backend/`)

| Command | What it does |
|---|---|
| `uv run pytest` | Run all tests |
| `uv run ruff check .` | Find code problems |
| `uv run ruff format .` | Auto-format code |
| `uv run alembic upgrade head` | Apply database migrations |
| `uv add <package>` | Add a dependency (updates `pyproject.toml` and `uv.lock`) |

## Project structure

```
.
├── backend/                 Python API (FastAPI)
│   ├── app/
│   │   ├── main.py          Creates the FastAPI app; /health endpoint
│   │   ├── core/            Settings and database connection
│   │   └── agents/ services/ models/ schemas/ messaging/ integrations/
│   │                        Placeholders from the initial plan (empty); final
│   │                        layout decided before Task 1.3 (decision log O-18)
│   ├── migrations/          Alembic database migrations
│   ├── tests/               pytest tests
│   ├── pyproject.toml       Dependencies and tool settings
│   └── uv.lock              Exact installed versions (commit it, never edit by hand)
├── dashboard/               Frontend placeholder (technology not decided: O-2)
├── docker/postgres/init/    SQL run once when the local database is first created
├── docs/                    Architecture, decision log, specifications
├── docker-compose.yml       Local PostgreSQL
└── .github/workflows/ci.yml Automated checks on every pull request
```

## Contributing

Read `CONTRIBUTING.md` before your first change, and `GIT_WORKFLOW.md` for basic Git commands.

## Team

10 members working in 5 teams.
