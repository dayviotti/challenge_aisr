# CSV Import Platform v2

A full-stack platform that processes financial CSV files through a 4-node pipeline: deterministic validation, AI-assisted disambiguation, and normalization to an internal model.

## What Was Built

- **Backend**: FastAPI with hexagonal architecture (domain / application / infrastructure / api)
- **Frontend**: React 18 + TypeScript + Tailwind, polling for live job status
- **Pipeline**: 5-node processing pipeline (deterministic → decision → LLM → validation → normalization)
- **LLM**: OpenAI (`gpt-4o-mini`) or Ollama (`llama3.2`) for resolving ambiguous currencies, cost types, and counterparty roles
- **Database**: SQLite (no external service needed), schema auto-created on startup

## Quick Start

```bash
cp .env.example .env
# Edit .env: set LLM_PROVIDER and the matching key/endpoint
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `LLM_PROVIDER` | ✅ | `OPENAI` or `OLLAMA` |
| `OPENAI_API_KEY` | If `LLM_PROVIDER=OPENAI` | OpenAI API key |
| `OLLAMA_ENDPOINT` | If `LLM_PROVIDER=OLLAMA` | Ollama base URL (e.g. `http://host.docker.internal:11434`) |

> Database connection is handled internally — no DB vars needed.

The backend will **refuse to start** with a descriptive error if a required variable is missing.

## How to Validate the Full Flow

1. Open http://localhost:3000
2. Click **Run Job** on any CSV tile (clean / invalid / messy)
3. You are redirected to the job detail page — it auto-refreshes
4. Once `COMPLETED`, metrics and error table are shown
5. Click **Run Job** on **messy** — this will trigger LLM resolution for ambiguous values

## CSV Files

| File | Content |
|------|---------|
| `clean.csv` | 20 valid rows, ISO currencies, proper formats |
| `invalid.csv` | 15 rows with missing fields, bad dates, negative amounts |
| `messy.csv` | 15 rows with ambiguous currencies ("pesos", "dólares"), cost types ("gasto"), roles ("proveedor") |

## Tests

```bash
# Backend
cd server
pip install -e ".[dev]"
python -m pytest -v --tb=short

# Frontend
cd client
npm install
npm run test -- --run
```

## Architecture

### Component Diagram

```mermaid
graph TD
    Browser["Browser (React)"]
    API["FastAPI API Layer"]
    UC["Use Cases (Application)"]
    Pipeline["4-Node Pipeline"]
    LLM["LLM Adapter (OpenAI | Ollama)"]
    DB["SQLite (via SQLAlchemy)"]
    CSV["CSV Fixtures (server/data/)"]

    Browser -->|HTTP| API
    API --> UC
    UC --> Pipeline
    UC --> DB
    Pipeline --> LLM
    Pipeline --> CSV
    Pipeline --> DB
```

### Job Processing Sequence

```mermaid
sequenceDiagram
    participant UI as React UI
    participant API as FastAPI
    participant UC as Use Case
    participant P as Pipeline
    participant LLM as LLM Adapter
    participant DB as SQLite

    UI->>API: POST /jobs {csv_type}
    API->>DB: INSERT job (PENDING)
    API-->>UI: {job_id, status: PENDING}
    API->>UC: run_job(job_id) [background thread]

    UC->>DB: UPDATE job → RUNNING
    UC->>P: parse CSV rows

    loop for each row
        P->>P: DeterministicNode (alias maps, format recovery)
        P->>P: DecisionNode (ambiguous or empty fields?)
        alt needs LLM
            P->>LLM: resolve(currency, cost_type, counterparty_role, email)
            LLM-->>P: {resolved fields, rationale, tokens}
        end
        P->>P: ValidationNode (record errors, never rejects)
        P->>P: NormalizationNode → NormalizedRecord (nulls for failed fields)
        P->>DB: INSERT normalized_record
        opt has errors or warnings
            P->>DB: INSERT row_error(s)
        end
    end

    UC->>DB: UPDATE job → COMPLETED (metrics)
    UI->>API: GET /jobs/{id} [polling]
    API-->>UI: {status, metrics}
```

## Assumptions

See [ASSUMPTIONS.md](ASSUMPTIONS.md) for the full list. Key ones:

- CSV columns assumed: `transaction_id`, `amount`, `currency`, `cost_type`, `counterparty_role`, `email`, `date`, `Extra_JSON`
- SQLite used instead of MySQL (simpler — no external service)
- CSV files are pre-bundled (not uploaded by user)
- Job processing is synchronous in a background thread

## Limitations

- SQLite has limited write concurrency — parallel jobs could contend
- LLM response quality depends on the model; `llama3.2` may produce inconsistent JSON
- No WebSocket — frontend polls every 2–3 seconds
- Ollama must be running on the host machine when using `LLM_PROVIDER=OLLAMA`

## What Would Improve with More Time

- Replace SQLite with PostgreSQL for concurrency
- Add Celery/RQ for true async job queue
- WebSocket for real-time progress streaming
- File upload instead of pre-bundled CSVs
- LangGraph for more complex/observable pipeline
- Frontend pagination for large error tables

## Architectural Decisions & Trade-offs

| Decision | Alternative | Reason |
|----------|-------------|--------|
| SQLite | MySQL | No external service, faster setup |
| Custom pipeline | LangGraph | Zero dependency, transparent control flow |
| Background thread | Celery | No Redis/broker needed for this scope |
| Ports & Adapters | Direct DB calls in API | LLM/DB can be swapped without touching domain |

## AI Usage Declaration

- **Claude Code** (Anthropic) was used to generate the full-stack implementation from the acceptance criteria
- The LLM integration in the product itself (OpenAI / Ollama) is used exclusively for resolving ambiguous field values in messy CSVs — it is never invoked for structurally valid, unambiguous rows
