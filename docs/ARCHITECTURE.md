# Architecture — CSV Import Platform v2

**Date:** 2026-04-16
**Stack:** React 18 + TypeScript + FastAPI + SQLite + Docker Compose

## Context

A platform that imports financial CSV files through a multi-stage pipeline: deterministic pre-normalization, optional LLM disambiguation, and strict validation. Three pre-bundled CSV files exercise the three scenarios: clean data, structurally invalid data, and semantically messy (real-world-format) data.

## Project Structure

```
client/     React 18 + Vite + Tailwind + React Query
server/     Python 3.12 + FastAPI (hexagonal architecture)
db/         init.sql reference schema
```

## Separation of Concerns — Three Distinct Outputs

The system produces three independent outputs:

| Output | Table | Description |
|--------|-------|-------------|
| **Execution metrics** | `jobs` | Total records, timing, status counters |
| **Row errors** | `row_errors` | Per-field errors and warnings with traceability |
| **Normalized model** | `normalized_records` | All processed rows; invalid fields stored as `null` / `UNKNOWN` |

**Every row produces a `NormalizedRecord` — no row is silently dropped.** Rows with validation errors have their failed fields stored as `null` or `UNKNOWN`, while the errors are simultaneously recorded in `row_errors`. This approach prioritizes data completeness: the caller can always join `row_errors` to identify records with quality issues, without losing the full row context in the normalized model.

## Backend Architecture (Hexagonal / Ports & Adapters)

```
domain/         Pure business entities — no framework imports
application/    Use cases + pipeline nodes
infrastructure/ Adapters: DB (SQLAlchemy/SQLite), LLM (OpenAI/Ollama), CSV parser
api/            FastAPI routers + Pydantic schemas
```

## Processing Pipeline (5 nodes)

### Unified flow — all CSV types

```
CSV row (any type)
  │
  ▼
[Node 0: DeterministicNode]  — alias mapping: AR$→ARS, proveedor→SUPPLIER, gasto→EXPENSE,
  │                             opex→EXPENSE, capex→COST; negative amounts → abs() + WARNING
  ▼
[Node 1: DecisionNode (allow_empty=True)]  — flags ambiguous AND empty fields
  │                                          (LLM can infer missing values from row context:
  │                                           description, counterparty_name, amount)
  │
  ├── needs LLM → [Node 2: LLMNode]  — call OpenAI/Ollama with full row context
  │                    │                 returns structured JSON with resolved fields
  │                    └── unavailable → field → UNKNOWN + FALLBACK warning
  │
  │  (resolution patched in-place before validation)
  │
  ▼
[Node 3: ValidationNode]  — runs against RESOLVED values
  │                          records errors but NEVER rejects rows
  ▼
[Node 4: NormalizationNode]  — always produces a NormalizedRecord for every row
                                fields that failed validation → null / UNKNOWN
                                sets ai_trace if LLM was used
```

**`allow_empty=True` is universal** — even for clean and invalid CSVs. When a `currency`, `cost_type`, or `counterparty_role` field is missing, the LLM is asked to infer it from the row's description, counterparty name, and amount. This is consistent: a structurally clean file may have legitimately blank optional fields that context can resolve.

### Validation strategy

"Apply deterministic rules first. If a field is semantically ambiguous (e.g. `opex`, `proveedor`, `AR$`), resolve it via rule mapping — and only call the LLM when the rule table cannot resolve it. Structural errors (unparseable date, NaN amount, missing required fields) are recorded as `ERROR`-severity entries in `row_errors`; normalization still proceeds with those fields set to `null`."

**Trade-off**: data completeness over strict integrity filtering. Every row reaches `normalized_records`; quality assessment is delegated to the consumer via `row_errors`. This avoids silent data loss and makes the pipeline easier to audit end-to-end.

### Resolution method traceability

Every auto-correction is recorded in `row_errors` with a `resolution_method`:

| Method | Meaning |
|--------|---------|
| `DETERMINISTIC` | Resolved by built-in alias table (e.g. `gasto` → `EXPENSE`) |
| `LLM` | Resolved by AI call (stored with model, tokens, rationale) |
| `FALLBACK` | LLM unavailable — defaulted to `UNKNOWN` |

## Database Design

SQLite, created via SQLAlchemy `create_all()` on app startup. Reference DDL in `db/init.sql`.

| Table | Purpose |
|-------|---------|
| `jobs` | Job lifecycle: status, metrics, timestamps |
| `job_events` | Audit trail of state transitions |
| `normalized_records` | Valid processed rows with internal model; `ai_trace` JSON for LLM rows |
| `row_errors` | Per-row errors AND auto-correction warnings (DETERMINISTIC/LLM/FALLBACK) |

Soft delete via `deleted_at` — no hard DELETEs in application code.

## LLM Integration

- **When to call**: only when deterministic alias table cannot resolve a field
- **Messy CSV**: called before validation — can infer empty fields from transaction context
- **Clean/Invalid CSV**: called after validation — only for non-empty ambiguous values
- **Context provided**: description, counterparty name, amount, known currency (enables inference like "honorarios paid to Estudio Legal → EXPENSE")
- **Fallback**: unavailable → field resolves to `UNKNOWN`, `FALLBACK` warning recorded, row still normalized
- **Tokens**: real values from OpenAI `usage` object; `null` for Ollama (not exposed in its API)

## Frontend Architecture

- React Query with 2-second polling while jobs are PENDING/RUNNING
- Typed API layer (`src/api/jobs.ts`) — one function per endpoint
- Collapsible sections for normalized records (with AI badge count) and errors
- Per-record AI trace expandable inline: model, token counts, rationale

## Trade-offs

| Decision | Alternative | Reason |
|----------|-------------|--------|
| SQLite | MySQL/Postgres | No external service — simpler local dev and Docker setup |
| Custom 5-node pipeline | LangGraph | No extra dependency; each node is independently testable |
| Sync background thread | Celery/RQ | Zero queue infrastructure for this batch size |
| Pre-bundled CSV | File upload | Focuses on pipeline quality; avoids multipart complexity |
| Deterministic pre-norm | LLM for all | Cheaper, faster, deterministic — LLM reserved for true ambiguity |
| Reject invalid → errors | Store with nulls | Model integrity; NaN amounts break financial calculations |

## Scaling Path

- Replace SQLite with PostgreSQL (only `DATABASE_URL` changes — same SQLAlchemy code)
- Move `run_job` to Celery worker for true async processing
- Add LangGraph for more complex agentic pipelines (tool-calling, multi-step reasoning)
- Stream job progress via WebSocket instead of polling
- Introduce Alembic for schema migrations as the model evolves
