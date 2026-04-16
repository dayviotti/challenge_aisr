from sqlalchemy.orm import Session
from app.infrastructure.database.models import JobModel


def list_jobs(db: Session) -> list[JobModel]:
    return db.query(JobModel).filter(JobModel.deleted_at.is_(None)).order_by(JobModel.created_at.desc()).all()
