# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repository Is

This repo contains a single Claude Code skill definition (`SKILL.md`) — not a runnable application. The skill generates complete full-stack projects from acceptance criteria Markdown files.

## Using the Skill

```
/full-stack-feature <criteria-file> [--repo-name <name>] [--private]
```

- `<criteria-file>`: path to a `.md` file containing acceptance criteria
- `--repo-name`: GitHub repo name (defaults to kebab-case filename)
- `--private`: creates a private GitHub repo (default: public)

## What the Skill Generates

A complete project at the current working directory:

| Layer | Stack |
|-------|-------|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS + React Query + React Router |
| Backend | Python 3.12 + FastAPI + SQLAlchemy + Alembic + pydantic-settings |
| Database | MySQL 8.0 |
| Infra | Docker Compose |
| Tests | pytest (backend), Vitest (frontend), MCP browser (E2E) |

## Generated Project Architecture

**Backend** follows hexagonal architecture (ports & adapters):
- `domain/` — pure business entities and rules, no framework imports
- `application/` — use cases that orchestrate domain + infrastructure
- `infrastructure/database/` — SQLAlchemy models + Alembic migrations
- `infrastructure/llm/` — OpenAI / Ollama adapter (if criteria require LLM)
- `api/` — FastAPI routers with Pydantic request/response schemas

**Frontend** structure:
- `src/api/` — one typed function per backend endpoint
- `src/types/` — TypeScript interfaces mirroring backend response contracts
- `src/pages/` — one folder per view; uses React Query for data fetching
- `src/components/` — shared UI components

## Running Generated Projects

```bash
cp .env.example .env   # fill in LLM_PROVIDER, DB credentials
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Running Tests in Generated Projects

```bash
# Backend
cd server && python -m pytest -v --tb=short

# Frontend
cd client && npm run test -- --run
```

## Key Design Constraints in Generated Code

- Database migrations **never** use `DELETE`, `DROP`, or `TRUNCATE` — soft delete via `deleted_at`
- All tables get `id`, `created_at`, `updated_at` columns
- `DATABASE_URL` is composed inside `docker-compose.yml` from DB vars — not set directly in `.env`
- Backend config validates all required env vars at startup and throws a descriptive error if any are missing
- Test naming convention: `test_<what>_<when>_<expected>.py`

## Modifying the Skill

The entire skill logic lives in `SKILL.md`. The `allowed-tools` frontmatter controls which tools Claude can use during skill execution. The 13-step workflow is sequential; each step depends on prior output (especially the entities/endpoints/business rules extracted in Step 1).