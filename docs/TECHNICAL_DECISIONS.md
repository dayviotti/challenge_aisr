# Technical Decisions — CSV Import Platform v2

Clarifications and decision rationale for design choices made during implementation.
Intended as a supplement to `ARCHITECTURE.md` and `ASSUMPTIONS.md`.

---

## 1. Pipeline Design

### Single unified flow for all CSV types

The pipeline uses one execution path for all three CSV types (`clean`, `invalid`, `messy`):

```
DeterministicNode → DecisionNode → LLMNode → ValidationNode → NormalizationNode
```

The `DecisionNode` runs with `allow_empty=True` for every CSV type. This means that even
in a structurally clean file, a missing `currency`, `cost_type`, or `counterparty_role`
field is sent to the LLM for inference — using the row's `description`, `counterparty_name`,
and `amount` as context.

**Why**: a clean CSV file can still have legitimately blank optional fields. The LLM provides
value there too (e.g. inferring that "honorarios" paid to "Estudio Legal" is an `EXPENSE` to a
`SUPPLIER`). Maintaining two separate flows would have introduced branching complexity for a
marginal determinism gain.

**Trade-off**: this means the LLM can be invoked on clean/invalid files for empty fields,
slightly increasing latency and LLM cost vs. a flow that only calls it for messy data.
Given the small batch size (tens of rows), this is acceptable.

---

## 2. Row Disposition — Every Row Produces a NormalizedRecord

Every row, regardless of validation outcome, produces an entry in `normalized_records`.
Fields that fail validation are stored as `null` or `UNKNOWN` rather than causing the row to be rejected.

**Why**: dropping rows silently would create a gap between `total_records` and the
sum of persisted rows. Consumers would need to cross-reference `row_errors` just to
reconstruct the full dataset. Storing all rows with quality flags in `row_errors` gives
the full picture in one place and simplifies auditing.

**Consequence for counting**:
- A row with at least one `ERROR` → counted as `invalid_records`
- A row with only `WARNING`s (no errors) → counted as `warning_records`
- A row with no errors and no warnings → counted as `valid_records`

`valid_records + invalid_records + warning_records == total_records` always.

---

## 3. Schema Management — SQLAlchemy auto-create vs Alembic

The database schema is created at application startup via SQLAlchemy `Base.metadata.create_all()`.
The file `db/init.sql` contains the equivalent DDL for reference and offline inspection.

**Why auto-create**: for a single-developer challenge with no schema evolution (no ALTER TABLE
scenarios), Alembic's overhead (env.py, alembic.ini, version history) provides no practical benefit
beyond what `create_all()` already provides. The SQLAlchemy models are the single source of truth.

**Path to Alembic**: once the schema needs to change post-deployment (e.g. adding a column to
`normalized_records`), replacing `create_all()` with Alembic migrations is a 30-minute refactor.
The models already define all constraints and relationships; Alembic would simply autogenerate
the initial revision from them.

---

## 4. LLM Invocation Criteria

### When the LLM IS invoked

| Field | Condition |
|-------|-----------|
| `currency` | Value is not in the 56-code ISO-4217 allow-list, or field is empty |
| `cost_type` | Value is not `COST` or `EXPENSE` (after deterministic alias mapping), or field is empty |
| `counterparty_role` | Value is not `CUSTOMER` or `SUPPLIER` (after alias mapping), or field is empty |
| `counterparty_email` | Email present but fails regex (e.g. `user@@domain.com`) |

### When the LLM is NOT invoked

- Amount validation, date parsing, required field presence — all deterministic, never LLM
- Any field that was already resolved by the deterministic alias table
- Fields that are structurally invalid in a way that context cannot help (e.g. negative amount) — these go directly to `row_errors` as `ERROR` and the LLM is not consulted

### Fallback

If the LLM call raises any exception (network error, invalid JSON response, token limit),
the ambiguous field resolves to `UNKNOWN` and a `FALLBACK` `WARNING` is recorded. The row
continues through validation and normalization. No job ever fails due to an LLM failure.

---

## 5. Resolution Traceability

Every auto-correction to a field is recorded in `row_errors` with a `resolution_method`:

| Method | Source | Example |
|--------|--------|---------|
| `DETERMINISTIC` | Alias table in `DeterministicNode` | `"gasto"` → `EXPENSE` |
| `LLM` | AI call (OpenAI or Ollama) | `"honorarios"` → `EXPENSE` with rationale |
| `FALLBACK` | LLM unavailable | `"honorarios"` → `UNKNOWN` |

This means `row_errors` contains both hard errors (severity `ERROR`) and informational
corrections (severity `WARNING`, code `UNMAPPABLE_VALUE`). Consumers can filter by severity
to distinguish between data quality issues and auto-resolutions.

---

## 6. Extra Endpoints Beyond Spec

Two endpoints were added beyond the five required in AC-5.1:

| Endpoint | Purpose |
|----------|---------|
| `GET /jobs/{id}/records` | Returns paginated `normalized_records` with inline `ai_trace` — used by the frontend to display processed rows |
| `GET /jobs/{id}/download` | Streams a CSV export of all normalized records with AI trace columns — useful for offline analysis |

These are additive and do not affect the required contract endpoints.

---

## 7. Ollama Token Counts

The Ollama adapter does not return `prompt_tokens` or `completion_tokens` — the Ollama
HTTP API does not expose token usage in its chat completion response. Both fields are stored
as `null` in `ai_trace` for Ollama-resolved rows. The `model` and `rationale` fields are
always populated regardless of provider.

---

## 8. Background Processing

Jobs run in a background thread via `asyncio.get_event_loop().run_in_executor()`. This means:
- The `POST /jobs` endpoint returns immediately with `PENDING` status
- The job transitions to `RUNNING` and `COMPLETED`/`FAILED` in a thread pool executor
- No external queue, broker, or worker process is needed

**Limitation**: SQLite's write concurrency is limited. Running two jobs simultaneously could
cause write contention. For production use, replace with PostgreSQL + Celery worker.

---

## 9. AI Usage Declaration

### Tools used during development

| Tool | Role |
|------|------|
| **Claude Code** (Anthropic, claude-sonnet-4-6) | Full-stack code generation from acceptance criteria |
| **VS Code** | IDE |

### Where AI is used in the product itself

- Resolving ambiguous `currency`, `cost_type`, `counterparty_role`, and malformed `email` values
- Only invoked when the deterministic alias table fails to resolve a value
- Returns structured JSON, never free text fed directly into the database

### Where AI is NOT used in the product

- Required field presence validation
- Date parsing and format recovery
- Amount parsing, sign correction, numeric validation
- Email format checking (regex is deterministic)
- Job state management, persistence, API routing

### Where AI would add value in a production version

- **Duplicate detection**: LLM embedding similarity to find semantically duplicate transactions
- **Anomaly detection**: flag statistical outliers in amounts or unusual counterparty patterns
- **Schema inference**: auto-map unknown CSV column names to the internal model
- **Classification expansion**: extend `cost_type` beyond `COST/EXPENSE/UNKNOWN` to a full GL code chart

### Where AI should be avoided in a production version

- Any deterministic rule that can be expressed as a lookup table (currency codes, country codes)
- Validation of structural constraints (non-null, numeric range, date format)
- Anything in the hot path where latency or cost per-row would be prohibitive at scale
- Security-critical decisions (access control, fraud detection without human-in-the-loop)
