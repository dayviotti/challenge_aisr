-- CSV Import Platform v2 — Reference Schema (SQLite)
-- Executed via SQLAlchemy create_all() on app startup
-- No DROP, DELETE, or TRUNCATE statements

CREATE TABLE IF NOT EXISTS jobs (
    id              TEXT PRIMARY KEY,
    csv_type        TEXT NOT NULL CHECK(csv_type IN ('clean', 'invalid', 'messy')),
    status          TEXT NOT NULL DEFAULT 'PENDING'
                        CHECK(status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')),
    total_records   INTEGER,
    valid_records   INTEGER,
    invalid_records INTEGER,
    warning_records INTEGER,
    duration_ms     INTEGER,
    started_at      TEXT,
    finished_at     TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    deleted_at      TEXT
);

CREATE INDEX IF NOT EXISTS idx_jobs_status     ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at);

CREATE TABLE IF NOT EXISTS job_events (
    id         TEXT PRIMARY KEY,
    job_id     TEXT NOT NULL REFERENCES jobs(id),
    status     TEXT NOT NULL CHECK(status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_job_events_job_id ON job_events(job_id);

CREATE TABLE IF NOT EXISTS normalized_records (
    id                  TEXT PRIMARY KEY,
    job_id              TEXT NOT NULL REFERENCES jobs(id),
    row_number          INTEGER NOT NULL,
    source_id           TEXT,
    transaction_date    TEXT,
    amount              REAL,
    currency            TEXT,
    cost_type           TEXT CHECK(cost_type IN ('COST', 'EXPENSE', 'UNKNOWN')),
    counterparty_role   TEXT CHECK(counterparty_role IN ('CUSTOMER', 'SUPPLIER', 'UNKNOWN')),
    counterparty_email  TEXT,
    counterparty_name   TEXT,
    counterparty_tax_id TEXT,
    description         TEXT,
    metadata            TEXT,   -- JSON stored as text
    metadata_raw        TEXT,   -- original string when Extra_JSON is invalid
    ai_trace            TEXT,   -- JSON: {model, rationale, prompt_tokens, completion_tokens}
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_normalized_records_job_id ON normalized_records(job_id);

CREATE TABLE IF NOT EXISTS row_errors (
    id         TEXT PRIMARY KEY,
    job_id     TEXT NOT NULL REFERENCES jobs(id),
    row_number INTEGER NOT NULL,
    field             TEXT NOT NULL,
    code              TEXT NOT NULL CHECK(code IN ('REQUIRED', 'INVALID_FORMAT', 'OUT_OF_RANGE', 'UNMAPPABLE_VALUE')),
    message           TEXT NOT NULL,
    severity          TEXT NOT NULL CHECK(severity IN ('ERROR', 'WARNING')),
    original_value    TEXT,
    resolved_value    TEXT,
    resolution_method TEXT CHECK(resolution_method IN ('LLM', 'FALLBACK')),
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_row_errors_job_id ON row_errors(job_id);
