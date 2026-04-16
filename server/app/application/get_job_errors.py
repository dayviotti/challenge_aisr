from sqlalchemy.orm import Session
from app.infrastructure.database.models import RowErrorModel


def get_job_errors(db: Session, job_id: str) -> list[RowErrorModel]:
    return (
        db.query(RowErrorModel)
        .filter(RowErrorModel.job_id == job_id)
        .order_by(RowErrorModel.row_number)
        .all()
    )
