from sqlalchemy import Column, String, Integer, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class JobModel(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True)
    csv_type = Column(String, nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    total_records = Column(Integer)
    valid_records = Column(Integer)
    invalid_records = Column(Integer)
    warning_records = Column(Integer)
    duration_ms = Column(Integer)
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    deleted_at = Column(DateTime)

    events = relationship("JobEventModel", back_populates="job", cascade="all, delete-orphan")
    records = relationship("NormalizedRecordModel", back_populates="job", cascade="all, delete-orphan")
    errors = relationship("RowErrorModel", back_populates="job", cascade="all, delete-orphan")


class JobEventModel(Base):
    __tablename__ = "job_events"

    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    job = relationship("JobModel", back_populates="events")


class NormalizedRecordModel(Base):
    __tablename__ = "normalized_records"

    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    row_number = Column(Integer, nullable=False)
    source_id = Column(String)
    transaction_date = Column(String)
    amount = Column(Float)
    currency = Column(String)
    cost_type = Column(String)
    counterparty_role = Column(String)
    counterparty_email = Column(String)
    counterparty_name = Column(String)
    counterparty_tax_id = Column(String)
    description = Column(Text)
    extra_metadata = Column("metadata", Text)
    metadata_raw = Column(Text)
    ai_trace = Column(Text)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    job = relationship("JobModel", back_populates="records")


class RowErrorModel(Base):
    __tablename__ = "row_errors"

    id = Column(String, primary_key=True)
    job_id = Column(String, ForeignKey("jobs.id"), nullable=False)
    row_number = Column(Integer, nullable=False)
    field = Column(String, nullable=False)
    code = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String, nullable=False)
    original_value = Column(Text)
    resolved_value = Column(Text)
    resolution_method = Column(String)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    job = relationship("JobModel", back_populates="errors")
