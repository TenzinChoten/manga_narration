# Manga Narrator

Backend foundation for **Manga Narrator** — a production application that will analyze manga/manhua pages, extract story information, maintain project-level memory, and generate YouTube-style narration scripts.

This repository currently implements **Step 1: Project Foundation** (FastAPI, PostgreSQL, SQLAlchemy, Alembic). Domain models and the AI pipeline are planned for later steps.

## Requirements

- Python 3.12+
- PostgreSQL 14+

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment Setup

Copy the example environment file and edit values for your machine:

```bash
cp .env.example .env
```

Required variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Async PostgreSQL URL, e.g. `postgresql+psycopg://user:pass@localhost:5432/manga_narrator` |

Optional variables: `ENVIRONMENT`, `LOG_LEVEL`, `DATABASE_ECHO` (see `.env.example`).

Never commit `.env` — it is listed in `.gitignore`.

## PostgreSQL Configuration

Create a database for local development:

```bash
createdb manga_narrator
```

Ensure `DATABASE_URL` in `.env` points to that database using the `postgresql+psycopg://` driver scheme.

## Running Migrations

Alembic is configured for async SQLAlchemy. No domain tables exist yet (Step 2).

Verify Alembic can load configuration:

```bash
alembic current
```

When models are added in Step 2, create and apply migrations:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Starting the FastAPI Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status": "ok"}
```

Interactive API docs: http://localhost:8000/docs

## Running Tests

Tests do not require a running PostgreSQL instance for the health check:

```bash
pytest
```

## Project Structure

```
app/
├── main.py              # Application factory and lifespan
├── config/settings.py   # pydantic-settings configuration
├── db/                  # Engine, sessions, declarative base
├── models/              # SQLAlchemy models (Step 2+)
├── schemas/             # Pydantic schemas
├── api/                 # Route modules and root router
├── services/            # Business logic (Step 2+)
└── core/                # Logging and exception handlers
migrations/              # Alembic migrations
tests/                   # pytest suite
```

Future manga data (projects, chapters, pages, panels, characters, etc.) will be scoped per-project for strict isolation.
