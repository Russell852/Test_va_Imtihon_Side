# ExamPro

Exam and practice platform for programming courses (teachers create tests, exams and C++ problems; students take them and track progress).
Architecture: [docs/architecture.md](docs/architecture.md). UI reference: [docs/design/Dizayn.png](docs/design/Dizayn.png).

| Part | Stack | Folder |
|---|---|---|
| API | FastAPI, SQLModel, psycopg 3, Alembic, PostgreSQL 16 | `backend/` |
| Web | Next.js (App Router, JavaScript, CSS Modules) | `frontend/` |
| Judge | C++ judge worker + Docker sandbox | `judge/` |

## Requirements
- Docker Desktop (Compose v2): PostgreSQL and the C++ sandbox containers
- Python 3.12, Node.js 22

## Setup
```bash
cp .env.example .env        # then change POSTGRES_PASSWORD (also inside DATABASE_URL and TEST_DATABASE_URL)
```

## Local development
The databases and the C++ judge worker run in Docker. The API and the web app run on the host with hot reload.

```bash
docker build -t exampro-sandbox:1 judge/sandbox   # once, and after changing judge/sandbox
docker compose up -d              # db, db_test and judge (worker; rebuild after changing backend or judge: up -d --build judge)

# backend (terminal 1)
cd backend
python3.12 -m venv .venv                          # Windows: py -3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt    # Windows: .venv\Scripts\pip
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload

# frontend (terminal 2)
cd frontend
npm install
npm run dev
```
- Web: http://localhost:3000
- API: http://localhost:8000/api/v1/health (docs at http://localhost:8000/docs)

Without the `judge` worker C++ submissions stay "queued" forever. It uses the same database as the API and
starts one sandbox container per submission; see its log with `docker compose logs -f judge`.
To check the whole chain (API -> queue -> worker -> sandbox), with the API running:
`cd backend && .venv/bin/python ../judge/smoke.py` (expects AC, WA and CE; fails with a hint if the worker is down).

The backend reads `../.env` (or `backend/.env`); `DATABASE_URL` and `TEST_DATABASE_URL` there point at `localhost`.
The frontend uses `http://localhost:8000/api/v1` by default; to change it, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

Stop the databases with `docker compose down` (the dev data stays in the `db_data` volume; `down -v` deletes it).

## Run everything in Docker (production-like)
`docker-compose.prod.yml` adds the `api` and `web` containers on top of `docker-compose.yml`:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build db api judge web
```
Build the sandbox image first (`docker build -t exampro-sandbox:1 judge/sandbox`): the `judge` container
starts one sandbox per submission through the Docker socket. The `api` container runs `alembic upgrade head` on start. `NEXT_PUBLIC_API_URL` is baked into the web build.

## Checks
```bash
cd backend && pytest -q           # needs db_test running (real PostgreSQL, not SQLite)
cd frontend && npm run lint
cd frontend && npm run build
```

## Migrations
```bash
cd backend
alembic revision --autogenerate -m "Add users table"   # then read and fix the generated file
alembic upgrade head
alembic downgrade -1
```
All database code is in `backend/app/db/` (engine, session, models, migrations). Migration files go to `backend/app/db/migrations/versions/`; `alembic.ini` stays in `backend/`.
Schema changes only through Alembic. `create_all()` is used only by the test fixtures.

## API errors
Every error has the shape `{"detail": "...", "code": "SOME_CODE"}`. Codes are listed in [docs/error-codes.md](docs/error-codes.md); the frontend maps them to Uzbek text in `frontend/src/lib/strings.uz.js`.
