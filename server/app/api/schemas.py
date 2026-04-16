from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel


class CreateJobRequest(BaseModel):
    csv_type: Literal["clean", "invalid", "messy"]


class CreateJobResponse(BaseModel):
    job_id: str
    status: str


class JobResponse(BaseModel):
    job_id: str
    csv_type: str
    status: str
    total_records: Optional[int] = None
    valid_records: Optional[int] = None
    invalid_records: Optional[int] = None
    warning_records: Optional[int] = None
    duration_ms: Optional[int] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime


class JobSummaryResponse(BaseModel):
    job_id: str
    status: str
    total_records: Optional[int] = None
    valid_records: Optional[int] = None
    invalid_records: Optional[int] = None
    warning_records: Optional[int] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_ms: Optional[int] = None


class RowErrorResponse(BaseModel):
    row_number: int
    field: str
    code: str
    message: str
    severity: str
    original_value: Optional[str] = None
    resolved_value: Optional[str] = None
    resolution_method: Optional[str] = None


class AiTraceResponse(BaseModel):
    model: str
    rationale: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


class NormalizedRecordResponse(BaseModel):
    row_number: int
    source_id: Optional[str] = None
    transaction_date: Optional[str] = None
    currency: Optional[str] = None
    amount: Optional[float] = None
    cost_type: Optional[str] = None
    counterparty_role: Optional[str] = None
    counterparty_email: Optional[str] = None
    counterparty_name: Optional[str] = None
    counterparty_tax_id: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict] = None
    ai_trace: Optional[AiTraceResponse] = None
