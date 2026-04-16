import json
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.infrastructure.database.models import (
    JobModel, JobEventModel, NormalizedRecordModel, RowErrorModel,
)
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.csv_parser import parse_csv
from app.infrastructure.llm.factory import get_llm_adapter
from app.application.pipeline.runner import process_row


def _transition(db: Session, job: JobModel, status: str) -> None:
    now = datetime.utcnow()
    job.status = status
    job.updated_at = now
    event = JobEventModel(
        id=str(uuid.uuid4()),
        job_id=job.id,
        status=status,
        created_at=now,
        updated_at=now,
    )
    db.add(event)
    db.commit()


def run_job(job_id: str) -> None:
    db: Session = SessionLocal()
    try:
        job = db.query(JobModel).filter(JobModel.id == job_id).first()
        if not job:
            return

        _transition(db, job, "RUNNING")
        job.started_at = datetime.utcnow()
        db.commit()

        try:
            rows = parse_csv(job.csv_type)
        except Exception as exc:
            job.finished_at = datetime.utcnow()
            db.commit()
            _transition(db, job, "FAILED")
            return

        llm = get_llm_adapter()
        total = len(rows)
        valid_count = 0
        invalid_count = 0
        warning_count = 0

        def _save_event(entry: Any) -> None:
            now = datetime.utcnow()
            db.add(RowErrorModel(
                id=str(uuid.uuid4()),
                job_id=job_id,
                row_number=entry.row_number,
                field=entry.field,
                code=entry.code.value,
                message=entry.message,
                severity=entry.severity.value,
                original_value=entry.original_value,
                resolved_value=entry.resolved_value,
                resolution_method=entry.resolution_method.value if entry.resolution_method else None,
                created_at=now,
                updated_at=now,
            ))

        for row in rows:
            result = process_row(job_id, row, llm)

            # Count: errors take priority over warnings for classification
            if result.errors:
                invalid_count += 1
            elif result.warnings:
                warning_count += 1
            else:
                valid_count += 1

            # Save ALL events — both errors and warnings (they are independent)
            for entry in result.errors + result.warnings:
                _save_event(entry)

            # Every row produces a NormalizedRecord — always save it
            if result.record:
                rec = result.record
                now = datetime.utcnow()
                db.add(NormalizedRecordModel(
                    id=str(uuid.uuid4()),
                    job_id=job_id,
                    row_number=rec.row_number,
                    source_id=rec.source_id,
                    transaction_date=rec.transaction_date,
                    amount=rec.amount,
                    currency=rec.currency,
                    cost_type=rec.cost_type.value if rec.cost_type else None,
                    counterparty_role=rec.counterparty_role.value if rec.counterparty_role else None,
                    counterparty_email=rec.counterparty_email,
                    counterparty_name=rec.counterparty_name,
                    counterparty_tax_id=rec.counterparty_tax_id,
                    description=rec.description,
                    extra_metadata=json.dumps(rec.metadata) if rec.metadata else None,
                    metadata_raw=rec.metadata_raw,
                    ai_trace=json.dumps({
                        "model": rec.ai_trace.model,
                        "rationale": rec.ai_trace.rationale,
                        "prompt_tokens": rec.ai_trace.prompt_tokens,
                        "completion_tokens": rec.ai_trace.completion_tokens,
                    }) if rec.ai_trace else None,
                    created_at=now,
                    updated_at=now,
                ))

        db.commit()

        finished = datetime.utcnow()
        duration_ms = int((finished - job.started_at).total_seconds() * 1000)
        job.finished_at = finished
        job.total_records = total
        job.valid_records = valid_count
        job.invalid_records = invalid_count
        job.warning_records = warning_count
        job.duration_ms = duration_ms
        db.commit()

        _transition(db, job, "COMPLETED")
    except Exception:
        db.rollback()
        job = db.query(JobModel).filter(JobModel.id == job_id).first()
        if job:
            job.finished_at = datetime.utcnow()
            db.commit()
            _transition(db, job, "FAILED")
    finally:
        db.close()
