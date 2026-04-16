from sqlalchemy.orm import Session
from app.infrastructure.database.models import JobModel


def get_job_summary(db: Session, job_id: str) -> JobModel | None:
    return db.query(JobModel).filter(JobModel.id == job_id, JobModel.deleted_at.is_(None)).first()
