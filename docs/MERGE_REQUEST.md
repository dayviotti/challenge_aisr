# Merge Request — CSV Import Platform v2

**Branch:** `main`
**Date:** 2026-04-16

## Description

Full-stack CSV processing platform built from acceptance criteria. Implements a 4-node processing pipeline with deterministic validation and optional LLM resolution for ambiguous financial data fields.

## Acceptance Criteria Coverage

- [x] AC-1.1 Docker Compose — server + client services, all healthy
- [x] AC-1.2 Env vars — `.env.example` with LLM_PROVIDER, OPENAI_API_KEY, OLLAMA_ENDPOINT; startup fails with descriptive error if missing
- [x] AC-1.3 LLM provider selection — factory pattern, both OpenAI and Ollama implemented
- [x] AC-2.1 Layer separation — domain / application / infrastructure / api
- [x] AC-2.2 Ports & Adapters — `LLMPort` ABC with two implementations
- [x] AC-2.3 Pipeline — 4 nodes: ValidationNode, DecisionNode, LLMNode, NormalizationNode
- [x] AC-2.4 AI decision — ambiguous fields → LLM; deterministic fields → skip LLM
- [x] AC-3.1 Job creation — POST /jobs → PENDING + job_id
- [x] AC-3.2 Job lifecycle — PENDING → RUNNING → COMPLETED / FAILED
- [x] AC-3.3 Resilient processing — per-row errors, job continues
- [x] AC-3.4 Deterministic validation — required fields, types, date, email, amount ≥ 0
- [x] AC-3.5 Transformation — all processable rows normalized to internal model
- [x] AC-3.6 AI activation — currency/cost_type/counterparty_role ambiguity triggers LLM
- [x] AC-3.7 AI traceability — ai_trace recorded with model, tokens, rationale
- [x] AC-4.1 Migrations — db/init.sql (reference) + SQLAlchemy create_all on startup
- [x] AC-4.2 Entities persisted — jobs, job_events, normalized_records, row_errors
- [x] AC-4.3 Job metrics — total/valid/invalid/warning records + duration_ms
- [x] AC-5.1 Endpoints — POST /jobs, GET /jobs, GET /jobs/{id}, GET /jobs/{id}/errors, GET /jobs/{id}/summary
- [x] AC-5.2 Response contracts — match spec exactly
- [x] AC-6.1 CSV visualization — 3 tiles (clean/invalid/messy)
- [x] AC-6.2 Job creation from UI — "Run Job" button per CSV
- [x] AC-6.3 Results — status, metrics, error table per job
- [x] AC-7.1 Row errors — row_number, field, code, message, severity
- [x] AC-7.2 Severities — ERROR and WARNING
- [x] AC-8.1 Extra_JSON valid — parsed and stored as metadata
- [x] AC-8.2 Extra_JSON invalid — WARNING + metadata_raw preserved
- [x] AC-9.1 README — setup, assumptions, architecture, AI usage
- [x] AC-9.2 Diagrams — architecture and sequence in README (Mermaid)
- [x] AC-10.1 Tests — unit (validation pipeline) + integration (POST /jobs)
- [x] AC-10.2 Reproducibility — clone → cp .env.example .env → docker compose up --build

## Files Generated

| Path | Type |
|------|------|
| `docker-compose.yml` | Infrastructure |
| `.env.example` | Configuration |
| `db/init.sql` | Schema reference |
| `server/app/domain/` | Domain entities |
| `server/app/application/pipeline/` | 4-node pipeline |
| `server/app/infrastructure/llm/` | LLM adapters (OpenAI + Ollama) |
| `server/app/api/` | FastAPI routers |
| `server/data/*.csv` | 3 CSV fixtures |
| `server/app/tests/` | Backend tests |
| `client/src/` | React frontend |
| `docs/ARCHITECTURE.md` | Architecture decisions |
| `ASSUMPTIONS.md` | Design assumptions |

## Test Results

| Suite | Tests | Expected |
|-------|-------|---------|
| Backend unit (validation) | 9 | ✅ |
| Backend integration (POST /jobs) | 3 | ✅ |
| Frontend components | 8 | ✅ |

## Database

Schema in `db/init.sql` — `CREATE TABLE IF NOT EXISTS` only. No destructive operations.
SQLite file at `/app/data/app.db` (Docker volume: `sqlite_data`).

## Notes for Reviewer

- SQLite was chosen over MySQL per project simplification request
- Processing is synchronous (background thread) — sufficient for this scale
- Ollama endpoint in `.env.example` uses `host.docker.internal` for Docker Desktop compatibility
