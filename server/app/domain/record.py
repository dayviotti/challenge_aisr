from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"


class ErrorCode(str, Enum):
    REQUIRED = "REQUIRED"
    INVALID_FORMAT = "INVALID_FORMAT"
    OUT_OF_RANGE = "OUT_OF_RANGE"
    UNMAPPABLE_VALUE = "UNMAPPABLE_VALUE"


class ResolutionMethod(str, Enum):
    DETERMINISTIC = "DETERMINISTIC"  # resolved by built-in rule/alias mapping
    LLM = "LLM"                      # resolved via AI call
    FALLBACK = "FALLBACK"             # AI unavailable, defaulted to UNKNOWN


class CostType(str, Enum):
    COST = "COST"
    EXPENSE = "EXPENSE"
    UNKNOWN = "UNKNOWN"


class CounterpartyRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    SUPPLIER = "SUPPLIER"
    UNKNOWN = "UNKNOWN"


@dataclass
class RowError:
    job_id: str
    row_number: int
    field: str
    code: ErrorCode
    message: str
    severity: Severity
    original_value: Optional[str] = None
    resolved_value: Optional[str] = None
    resolution_method: Optional[ResolutionMethod] = None


@dataclass
class AiTrace:
    model: str
    rationale: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


@dataclass
class NormalizedRecord:
    job_id: str
    row_number: int
    source_id: Optional[str] = None
    transaction_date: Optional[str] = None
    amount: Optional[float] = None
    currency: Optional[str] = None
    cost_type: Optional[CostType] = None
    counterparty_role: Optional[CounterpartyRole] = None
    counterparty_email: Optional[str] = None
    counterparty_name: Optional[str] = None
    counterparty_tax_id: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict] = None
    metadata_raw: Optional[str] = None
    ai_trace: Optional[AiTrace] = None
