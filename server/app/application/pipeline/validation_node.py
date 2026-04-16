import re
from datetime import datetime
from typing import Any

from app.domain.record import RowError, ErrorCode, Severity

REQUIRED_FIELDS = [
    "source_id",
    "transaction_date",
    "currency",
    "amount",
    "counterparty_tax_id",
    "counterparty_email",
    "counterparty_role",
    "cost_type",
]

ISO_4217 = {
    "USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "CNY", "SEK", "NZD",
    "MXN", "SGD", "HKD", "NOK", "KRW", "TRY", "INR", "BRL", "ZAR", "ARS",
    "CLP", "COP", "PEN", "UYU", "BOB", "PYG", "DKK", "PLN", "CZK", "HUF",
    "RON", "BGN", "HRK", "RUB", "UAH", "ILS", "SAR", "AED", "QAR", "KWD",
    "BHD", "OMR", "EGP", "NGN", "KES", "GHS", "MYR", "THB", "IDR", "PHP",
    "VND", "PKR", "BDT", "LKR",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_COST_TYPES = {"COST", "EXPENSE"}
VALID_COUNTERPARTY_ROLES = {"CUSTOMER", "SUPPLIER"}


def validate_row(job_id: str, row: dict[str, Any]) -> list[RowError]:
    row_number = row.get("_row_number", 0)
    errors: list[RowError] = []

    for field in REQUIRED_FIELDS:
        val = str(row.get(field, "")).strip()
        if not val:
            errors.append(RowError(
                job_id=job_id, row_number=row_number, field=field,
                code=ErrorCode.REQUIRED,
                message=f"Field '{field}' is required but missing or empty",
                severity=Severity.ERROR,
                original_value="",
            ))

    if not errors:
        amount_str = str(row.get("amount", "")).strip()
        try:
            amount = float(amount_str)
            if amount < 0:
                errors.append(RowError(
                    job_id=job_id, row_number=row_number, field="amount",
                    code=ErrorCode.OUT_OF_RANGE,
                    message=f"Amount must be non-negative, got {amount}",
                    severity=Severity.ERROR,
                    original_value=amount_str,
                ))
        except (ValueError, TypeError):
            errors.append(RowError(
                job_id=job_id, row_number=row_number, field="amount",
                code=ErrorCode.INVALID_FORMAT,
                message=f"Amount '{amount_str}' is not a valid number",
                severity=Severity.ERROR,
                original_value=amount_str,
            ))

        date_str = str(row.get("transaction_date", "")).strip()
        if not DATE_RE.match(date_str):
            errors.append(RowError(
                job_id=job_id, row_number=row_number, field="transaction_date",
                code=ErrorCode.INVALID_FORMAT,
                message=f"Date '{date_str}' must be ISO-8601 (YYYY-MM-DD)",
                severity=Severity.ERROR,
                original_value=date_str,
            ))
        else:
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                errors.append(RowError(
                    job_id=job_id, row_number=row_number, field="transaction_date",
                    code=ErrorCode.INVALID_FORMAT,
                    message=f"Date '{date_str}' is not a valid calendar date",
                    severity=Severity.ERROR,
                    original_value=date_str,
                ))

        email_str = str(row.get("counterparty_email", "")).strip()
        if not EMAIL_RE.match(email_str):
            errors.append(RowError(
                job_id=job_id, row_number=row_number, field="counterparty_email",
                code=ErrorCode.INVALID_FORMAT,
                message=f"Email '{email_str}' is not valid",
                severity=Severity.ERROR,
                original_value=email_str,
            ))

    return errors


def is_currency_ambiguous(currency: str) -> bool:
    return currency.upper() not in ISO_4217


def is_cost_type_ambiguous(cost_type: str) -> bool:
    return cost_type.upper() not in VALID_COST_TYPES


def is_counterparty_role_ambiguous(counterparty_role: str) -> bool:
    return counterparty_role.upper() not in VALID_COUNTERPARTY_ROLES
