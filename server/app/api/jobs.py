import asyncio
import csv
import io
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.infrastructure.database.session import get_db
from app.infrastructure.database.models import NormalizedRecordModel
from app.api.schemas import (
    CreateJobRequest, CreateJobResponse, JobResponse,
    JobSummaryResponse, RowErrorResponse,
    NormalizedRecordResponse, AiTraceResponse,
)
from app.application.create_job import create_job
from app.application.process_job import run_job
from app.application.list_jobs import list_jobs
from app.application.get_job import get_job
from app.application.get_job_errors import get_job_errors
from app.application.get_job_summary import get_job_summary

router = APIRouter(prefix="/jobs", tags=["jobs"])

_DOWNLOAD_HEADERS = [
    "row_number", "source_id", "transaction_date", "currency", "amount",
    "cost_type", "counterparty_role", "counterparty_email",
    "counterparty_name", "counterparty_tax_id", "description",
    "metadata", "metadata_raw", "ai_model", "ai_rationale",
    "ai_prompt_tokens", "ai_completion_tokens",
]


@router.post("", response_model=CreateJobResponse, status_code=201)
async def create_job_endpoint(body: CreateJobRequest, db: Session = Depends(get_db)):
    job_id = create_job(db, body.csv_type)
    asyncio.get_event_loop().run_in_executor(None, run_job, job_id)
    return CreateJobResponse(job_id=job_id, status="PENDING")


@router.get("", response_model=list[JobResponse])
def list_jobs_endpoint(db: Session = Depends(get_db)):
    jobs = list_jobs(db)
    return [
        JobResponse(
            job_id=j.id, csv_type=j.csv_type, status=j.status,
            total_records=j.total_records, valid_records=j.valid_records,
            invalid_records=j.invalid_records, warning_records=j.warning_records,
            duration_ms=j.duration_ms, started_at=j.started_at,
            finished_at=j.finished_at, created_at=j.created_at,
        )
        for j in jobs
    ]


@router.get("/{job_id}", response_model=JobResponse)
def get_job_endpoint(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse(
        job_id=job.id, csv_type=job.csv_type, status=job.status,
        total_records=job.total_records, valid_records=job.valid_records,
        invalid_records=job.invalid_records, warning_records=job.warning_records,
        duration_ms=job.duration_ms, started_at=job.started_at,
        finished_at=job.finished_at, created_at=job.created_at,
    )


@router.get("/{job_id}/errors", response_model=list[RowErrorResponse])
def get_errors_endpoint(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    errors = get_job_errors(db, job_id)
    return [
        RowErrorResponse(
            row_number=e.row_number, field=e.field, code=e.code,
            message=e.message, severity=e.severity,
            original_value=e.original_value,
            resolved_value=e.resolved_value,
            resolution_method=e.resolution_method,
        )
        for e in errors
    ]


@router.get("/{job_id}/summary", response_model=JobSummaryResponse)
def get_summary_endpoint(job_id: str, db: Session = Depends(get_db)):
    job = get_job_summary(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobSummaryResponse(
        job_id=job.id, status=job.status,
        total_records=job.total_records, valid_records=job.valid_records,
        invalid_records=job.invalid_records, warning_records=job.warning_records,
        started_at=job.started_at, finished_at=job.finished_at,
        duration_ms=job.duration_ms,
    )


@router.get("/{job_id}/records", response_model=list[NormalizedRecordResponse])
def get_records_endpoint(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    records = (
        db.query(NormalizedRecordModel)
        .filter(NormalizedRecordModel.job_id == job_id)
        .order_by(NormalizedRecordModel.row_number)
        .all()
    )
    result = []
    for rec in records:
        ai_trace = None
        if rec.ai_trace:
            raw = json.loads(rec.ai_trace)
            ai_trace = AiTraceResponse(
                model=raw.get("model", ""),
                rationale=raw.get("rationale"),
                prompt_tokens=raw.get("prompt_tokens"),
                completion_tokens=raw.get("completion_tokens"),
            )
        metadata = None
        if rec.extra_metadata:
            try:
                metadata = json.loads(rec.extra_metadata)
            except Exception:
                metadata = None
        result.append(NormalizedRecordResponse(
            row_number=rec.row_number,
            source_id=rec.source_id,
            transaction_date=rec.transaction_date,
            currency=rec.currency,
            amount=rec.amount,
            cost_type=rec.cost_type,
            counterparty_role=rec.counterparty_role,
            counterparty_email=rec.counterparty_email,
            counterparty_name=rec.counterparty_name,
            counterparty_tax_id=rec.counterparty_tax_id,
            description=rec.description,
            metadata=metadata,
            ai_trace=ai_trace,
        ))
    return result


@router.get("/{job_id}/download")
def download_corrected_csv(job_id: str, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status not in ("COMPLETED", "FAILED"):
        raise HTTPException(status_code=400, detail="Job not finished yet")

    records = (
        db.query(NormalizedRecordModel)
        .filter(NormalizedRecordModel.job_id == job_id)
        .order_by(NormalizedRecordModel.row_number)
        .all()
    )

    def generate():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(_DOWNLOAD_HEADERS)
        yield buf.getvalue()
        for rec in records:
            buf.seek(0)
            buf.truncate(0)
            ai = json.loads(rec.ai_trace) if rec.ai_trace else {}
            writer.writerow([
                rec.row_number,
                rec.source_id or "",
                rec.transaction_date or "",
                rec.currency or "",
                rec.amount if rec.amount is not None else "",
                rec.cost_type or "",
                rec.counterparty_role or "",
                rec.counterparty_email or "",
                rec.counterparty_name or "",
                rec.counterparty_tax_id or "",
                rec.description or "",
                rec.extra_metadata or "",
                rec.metadata_raw or "",
                ai.get("model", ""),
                ai.get("rationale", ""),
                ai.get("prompt_tokens", ""),
                ai.get("completion_tokens", ""),
            ])
            yield buf.getvalue()

    return StreamingResponse(
        generate(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=job_{job_id[:8]}_corrected.csv"},
    )
