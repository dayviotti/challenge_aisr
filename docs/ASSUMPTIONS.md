# Assumptions

Decisions taken where the acceptance criteria were ambiguous or silent.

| # | Area | Assumption taken | Alternative possible |
|---|------|-----------------|----------------------|
| 1 | CSV schema | Columns: `transaction_id`, `amount`, `currency`, `cost_type`, `counterparty_role`, `email`, `date`, `Extra_JSON` | Criteria did not specify exact column names |
| 2 | Database | SQLite chosen over MySQL for reduced infrastructure complexity | MySQL would be better for production concurrency |
| 3 | Processing | Jobs run synchronously in a background thread via `run_in_executor` — no job queue | Celery/RQ for larger scale |
| 4 | LLM models | OpenAI: `gpt-4o-mini` hardcoded; Ollama: `llama3.2` hardcoded | Other models could be used |
| 5 | Row errors vs job failure | Missing required column or validation error → per-row ERROR, job continues (COMPLETED). Only unreadable CSV file → job FAILED | Could treat missing columns as a structural failure |
| 6 | CSV files | Pre-bundled with the repo at `server/data/`; user selects by type (not uploads) | Could allow file upload |
| 7 | `transaction_id` | Stored as informational metadata in normalized_records; not used as DB unique key | Could be enforced as unique per job |
| 8 | `warning_records` counter | A row with any WARNING (but no ERROR) counts as a warning record (not a valid record) | Could count as valid + warnings |
| 9 | Ollama endpoint in Docker | `http://host.docker.internal:11434` allows calling host Ollama from inside container | Only works on Docker Desktop (Mac/Win); Linux needs `--add-host` |
| 10 | Pipeline implementation | Custom 5-node pipeline instead of LangGraph — simpler, no extra dependency | LangGraph provides better observability for complex graphs |
