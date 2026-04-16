import pytest
from app.application.pipeline.validation_node import validate_row
from app.domain.record import ErrorCode, Severity

VALID_ROW = {
    "_row_number": 2,
    "source_id": "TX-0001",
    "transaction_date": "2026-02-01",
    "currency": "ARS",
    "amount": "125000.00",
    "counterparty_name": "Aceros del Sur SA",
    "counterparty_tax_id": "30-71234567-8",
    "counterparty_email": "compras@acerosdelsur.com",
    "counterparty_role": "SUPPLIER",
    "cost_type": "COST",
    "description": "Compra de materia prima",
}


def _row(**overrides):
    return {**VALID_ROW, **overrides}


def test_validate_row_valid_row_when_all_fields_correct_returns_no_errors():
    errors = validate_row("job-1", VALID_ROW)
    assert errors == []


def test_validate_row_missing_required_field_when_source_id_empty_returns_required_error():
    errors = validate_row("job-1", _row(source_id=""))
    assert any(e.field == "source_id" and e.code == ErrorCode.REQUIRED for e in errors)


def test_validate_row_invalid_date_when_not_iso_format_returns_invalid_format():
    errors = validate_row("job-1", _row(transaction_date="01/02/2026"))
    assert any(e.field == "transaction_date" and e.code == ErrorCode.INVALID_FORMAT for e in errors)


def test_validate_row_invalid_date_when_impossible_calendar_returns_invalid_format():
    errors = validate_row("job-1", _row(transaction_date="2026-02-31"))
    assert any(e.field == "transaction_date" and e.code == ErrorCode.INVALID_FORMAT for e in errors)


def test_validate_row_negative_amount_when_below_zero_returns_out_of_range():
    errors = validate_row("job-1", _row(amount="-1500.00"))
    assert any(e.field == "amount" and e.code == ErrorCode.OUT_OF_RANGE for e in errors)


def test_validate_row_non_numeric_amount_when_text_returns_invalid_format():
    errors = validate_row("job-1", _row(amount="abc"))
    assert any(e.field == "amount" and e.code == ErrorCode.INVALID_FORMAT for e in errors)


def test_validate_row_unparseable_amount_when_comma_decimal_returns_invalid_format():
    # "98.000,00" not pre-normalized (clean/invalid CSVs don't normalize amounts)
    errors = validate_row("job-1", _row(amount="98.000,00"))
    assert any(e.field == "amount" and e.code == ErrorCode.INVALID_FORMAT for e in errors)


def test_validate_row_invalid_email_when_double_at_returns_invalid_format():
    errors = validate_row("job-1", _row(counterparty_email="soporte@@bancorioplata.com"))
    assert any(e.field == "counterparty_email" and e.code == ErrorCode.INVALID_FORMAT for e in errors)


def test_validate_row_missing_tax_id_when_empty_returns_required_error():
    errors = validate_row("job-1", _row(counterparty_tax_id=""))
    assert any(e.field == "counterparty_tax_id" and e.code == ErrorCode.REQUIRED for e in errors)


def test_validate_row_missing_date_when_empty_returns_required_error():
    errors = validate_row("job-1", _row(transaction_date=""))
    assert any(e.field == "transaction_date" and e.code == ErrorCode.REQUIRED for e in errors)


def test_validate_row_error_severity_when_required_field_missing_is_error():
    errors = validate_row("job-1", _row(amount=""))
    assert all(e.severity == Severity.ERROR for e in errors if e.field == "amount")
