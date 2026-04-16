from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class JobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class CsvType(str, Enum):
    CLEAN = "clean"
    INVALID = "invalid"
    MESSY = "messy"


@dataclass
class Job:
    id: str
    csv_type: CsvType
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    total_records: Optional[int] = None
    valid_records: Optional[int] = None
    invalid_records: Optional[int] = None
    warning_records: Optional[int] = None
    duration_ms: Optional[int] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None


@dataclass
class JobEvent:
    id: str
    job_id: str
    status: JobStatus
    created_at: datetime
    updated_at: datetime
