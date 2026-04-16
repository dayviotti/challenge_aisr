import json
from typing import Any, Optional

from app.domain.record import (
    NormalizedRecord, AiTrace, RowError, Severity, ErrorCode,
    CostType, CounterpartyRole,
)
from app.infrastructure.llm.port import AmbiguityResolution


def _parse_extra_json(
    job_id: str, row_number: int, raw: str
) -> tuple[Optional[dict], Optional[str], list[RowError]]:
    warnings: list[RowError] = []
    if not raw or not raw.strip():
        return None, None, warnings
    metadata_raw = raw  # always preserve original string
    try:
        parsed = json.loads(raw)
        return parsed, metadata_raw, warnings
    except (json.JSONDecodeError, ValueError):
        warnings.append(RowError(
            job_id=job_id,
            row_number=row_number,
            field="Extra_JSON",
            code=ErrorCode.INVALID_FORMAT,
            message="Extra_JSON is not valid JSON; stored as raw string only",
            severity=Severity.WARNING,
            original_value=raw[:200] if raw else None,
        ))
        return None, metadata_raw, warnings


def _to_cost_type(value: Optional[str]) -> Optional[CostType]:
    if not value:
        return None
    upper = value.upper()
    if upper == "COST":
        return CostType.COST
    if upper == "EXPENSE":
        return CostType.EXPENSE
    if upper == "UNKNOWN":
        return CostType.UNKNOWN
    return None


def _to_counterparty_role(value: Optional[str]) -> Optional[CounterpartyRole]:
    if not value:
        return None
    upper = value.upper()
    if upper == "CUSTOMER":
        return CounterpartyRole.CUSTOMER
    if upper == "SUPPLIER":
        return CounterpartyRole.SUPPLIER
    if upper == "UNKNOWN":
        return CounterpartyRole.UNKNOWN
    return None


def normalize_row(
    job_id: str,
    row: dict[str, Any],
    resolution: Optional[AmbiguityResolution],
) -> tuple[NormalizedRecord, list[RowError]]:
    row_number = row.get("_row_number", 0)
    warnings: list[RowError] = []

    currency = str(row.get("currency", "")).strip()
    cost_type_raw = str(row.get("cost_type", "")).strip()
    counterparty_role_raw = str(row.get("counterparty_role", "")).strip()

    if resolution:
        if resolution.currency:
            currency = resolution.currency
        if resolution.cost_type:
            cost_type_raw = resolution.cost_type
        if resolution.counterparty_role:
            counterparty_role_raw = resolution.counterparty_role

    metadata, metadata_raw, extra_warnings = _parse_extra_json(
        job_id, row_number, row.get("Extra_JSON", "")
    )
    warnings.extend(extra_warnings)

    ai_trace = None
    if resolution and resolution.model != "none":
        ai_trace = AiTrace(
            model=resolution.model,
            rationale=resolution.rationale,
            prompt_tokens=resolution.prompt_tokens,
            completion_tokens=resolution.completion_tokens,
        )

    try:
        amount = float(str(row.get("amount", "")).strip())
    except (ValueError, TypeError):
        amount = None

    record = NormalizedRecord(
        job_id=job_id,
        row_number=row_number,
        source_id=str(row.get("source_id", "")).strip() or None,
        transaction_date=str(row.get("transaction_date", "")).strip() or None,
        amount=amount,
        currency=currency.upper() if currency else None,
        cost_type=_to_cost_type(cost_type_raw),
        counterparty_role=_to_counterparty_role(counterparty_role_raw),
        counterparty_email=str(row.get("counterparty_email", "")).strip() or None,
        counterparty_name=str(row.get("counterparty_name", "")).strip() or None,
        counterparty_tax_id=str(row.get("counterparty_tax_id", "")).strip() or None,
        description=str(row.get("description", "")).strip() or None,
        metadata=metadata,
        metadata_raw=metadata_raw,
        ai_trace=ai_trace,
    )
    return record, warnings
