import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.infrastructure.database.models import JobModel, JobEventModel


def create_job(db: Session, csv_type: str) -> str:
    now = datetime.utcnow()
    job_id = str(uuid.uuid4())

    job = JobModel(
        id=job_id,
        csv_type=csv_type,
        status="PENDING",
        created_at=now,
        updated_at=now,
    )
    db.add(job)

    event = JobEventModel(
        id=str(uuid.uuid4()),
        job_id=job_id,
        status="PENDING",
        created_at=now,
        updated_at=now,
    )
    db.add(event)
    db.commit()
    return job_id
