export type CsvType = 'clean' | 'invalid' | 'messy'
export type JobStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED'
export type Severity = 'ERROR' | 'WARNING'
export type ErrorCode = 'REQUIRED' | 'INVALID_FORMAT' | 'OUT_OF_RANGE' | 'UNMAPPABLE_VALUE'

export interface Job {
  job_id: string
  csv_type: CsvType
  status: JobStatus
  total_records: number | null
  valid_records: number | null
  invalid_records: number | null
  warning_records: number | null
  duration_ms: number | null
  started_at: string | null
  finished_at: string | null
  created_at: string
}

export interface JobSummary {
  job_id: string
  status: JobStatus
  total_records: number | null
  valid_records: number | null
  invalid_records: number | null
  warning_records: number | null
  started_at: string | null
  finished_at: string | null
  duration_ms: number | null
}

export type ResolutionMethod = 'LLM' | 'FALLBACK'

export interface RowError {
  row_number: number
  field: string
  code: ErrorCode
  message: string
  severity: Severity
  original_value: string | null
  resolved_value: string | null
  resolution_method: ResolutionMethod | null
}

export interface CreateJobResponse {
  job_id: string
  status: string
}

export interface AiTrace {
  model: string
  rationale: string | null
  prompt_tokens: number | null
  completion_tokens: number | null
}

export interface NormalizedRecord {
  row_number: number
  source_id: string | null
  transaction_date: string | null
  currency: string | null
  amount: number | null
  cost_type: string | null
  counterparty_role: string | null
  counterparty_email: string | null
  counterparty_name: string | null
  counterparty_tax_id: string | null
  description: string | null
  metadata: Record<string, unknown> | null
  ai_trace: AiTrace | null
}
