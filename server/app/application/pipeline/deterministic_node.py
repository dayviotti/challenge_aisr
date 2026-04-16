"""
Deterministic pre-normalization applied to ALL CSV types before validation.

Order of operations:
1. Amount format recovery  (e.g. "98.000,00" → "98000.00" for all CSVs)
2. Negative amount → abs()
3. Date format recovery    (e.g. "2026/02/03" → "2026-02-03" for all CSVs)
4. Currency alias mapping  (e.g. "AR$" → "ARS")
5. cost_type alias mapping (e.g. "gasto" → "EXPENSE")
6. counterparty_role alias (e.g. "proveedor" → "SUPPLIER")

After this step, only truly unresolvable values remain for the LLM.
"""
import re
from datetime import datetime
from typing import Any

from app.domain.record import RowError, ErrorCode, Severity, ResolutionMethod
from app.application.pipeline.validation_node import ISO_4217

# ---------------------------------------------------------------------------
# Format recovery helpers
# ---------------------------------------------------------------------------

_DATE_FORMATS = [
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d",
    "%b %d %Y", "%B %d %Y", "%m/%d/%Y", "%d %b %Y",
]


def _normalize_date(s: str) -> str:
    """Try multiple date formats; return ISO-8601 string or original if all fail."""
    s = s.strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s  # calendar-impossible or truly unparseable → validation will flag


def _normalize_amount(s: str) -> str:
    """
    Normalize Argentine/mixed number formats to a plain decimal string.
    Examples: "98.000,00" → "98000.00"  |  "1,500.00" → "1500.00"
    Does NOT handle the sign — abs() is applied separately after this step.
    """
    s = s.strip().strip("\"'")
    if not s:
        return s
    negative = s.startswith("-")
    body = s[1:] if negative else s

    if "," in body and "." in body:
        if body.rfind(",") > body.rfind("."):
            # Argentine: dot = thousands, comma = decimal  e.g. "98.000,00"
            body = body.replace(".", "").replace(",", ".")
        else:
            # US: comma = thousands, dot = decimal  e.g. "1,500.00"
            body = body.replace(",", "")
    elif "," in body:
        body = body.replace(",", ".")
    elif re.search(r"\.\d{3}$", body):
        # Ends in exactly 3 digits after dot → Argentine thousands separator
        body = body.replace(".", "")

    return f"-{body}" if negative else body


# ---------------------------------------------------------------------------
# Alias tables
# ---------------------------------------------------------------------------

CURRENCY_ALIASES: dict[str, str] = {
    "ar$": "ARS", "ars": "ARS", "peso": "ARS", "pesos": "ARS",
    "peso argentino": "ARS", "$ arg": "ARS",
    "u$s": "USD", "usd": "USD", "us$": "USD", "u$d": "USD",
    "dolar": "USD", "dolares": "USD", "dólares": "USD", "dollar": "USD", "dollars": "USD",
    "eur": "EUR", "euro": "EUR", "euros": "EUR",
    "gbp": "GBP", "pound": "GBP", "pounds": "GBP",
    "brl": "BRL", "real": "BRL", "reais": "BRL", "reales": "BRL",
    "jpy": "JPY", "yen": "JPY",
    "cny": "CNY", "yuan": "CNY", "rmb": "CNY",
    "chf": "CHF",
    "mxn": "MXN", "peso mexicano": "MXN",
    "uyu": "UYU", "peso uruguayo": "UYU",
    "clp": "CLP", "peso chileno": "CLP",
    "cop": "COP", "peso colombiano": "COP",
}

COST_TYPE_ALIASES: dict[str, str] = {
    "cost": "COST", "costo": "COST", "coste": "COST", "costos": "COST",
    "capex": "COST", "capital": "COST", "inversion": "COST", "inversión": "COST",
    "activo": "COST",
    "expense": "EXPENSE", "gasto": "EXPENSE", "gastos": "EXPENSE",
    "opex": "EXPENSE", "indirect": "EXPENSE", "overhead": "EXPENSE",
    "services": "EXPENSE", "servicios": "EXPENSE",
    "honorarios": "EXPENSE", "comision": "EXPENSE", "comisión": "EXPENSE",
    "alquiler": "EXPENSE", "rent": "EXPENSE",
    "operating": "EXPENSE",   # OPERATING → operational → EXPENSE
    "unknown": "UNKNOWN",
}

COUNTERPARTY_ROLE_ALIASES: dict[str, str] = {
    "customer": "CUSTOMER", "cliente": "CUSTOMER", "client": "CUSTOMER",
    "clientes": "CUSTOMER", "buyer": "CUSTOMER", "comprador": "CUSTOMER",
    "supplier": "SUPPLIER", "proveedor": "SUPPLIER", "vendor": "SUPPLIER",
    "vendedor": "SUPPLIER", "proveedora": "SUPPLIER", "vendors": "SUPPLIER",
    "bank": "SUPPLIER", "banco": "SUPPLIER",
    "unknown": "UNKNOWN",
}


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------

def pre_normalize(job_id: str, row: dict[str, Any]) -> tuple[dict[str, Any], list[RowError]]:
    """
    Returns a modified copy of the row and a list of auto-correction WARNINGs.
    Never raises — unresolvable values are left for the LLM.
    """
    row = dict(row)
    warnings: list[RowError] = []
    row_number = row.get("_row_number", 0)

    # ── 1. Amount format recovery (all CSVs) ─────────────────────────────────
    amount_str = str(row.get("amount", "")).strip()
    if amount_str:
        recovered = _normalize_amount(amount_str)
        if recovered != amount_str:
            try:
                float(recovered)  # verify it's now a valid number
                row["amount"] = recovered
                warnings.append(RowError(
                    job_id=job_id, row_number=row_number, field="amount",
                    code=ErrorCode.INVALID_FORMAT,
                    message=f"Amount format '{amount_str}' normalized to '{recovered}'",
                    severity=Severity.WARNING,
                    original_value=amount_str,
                    resolved_value=recovered,
                    resolution_method=ResolutionMethod.DETERMINISTIC,
                ))
                amount_str = recovered
            except (ValueError, TypeError):
                pass  # still unparseable — ValidationNode will flag it

    # ── 2. Negative amount → absolute value ──────────────────────────────────
    try:
        amount_val = float(amount_str)
        if amount_val < 0:
            abs_val = abs(amount_val)
            abs_str = str(int(abs_val)) if abs_val == int(abs_val) else str(abs_val)
            row["amount"] = abs_str
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="amount",
                code=ErrorCode.OUT_OF_RANGE,
                message=f"Negative amount {amount_val} converted to absolute value {abs_val}",
                severity=Severity.WARNING,
                original_value=amount_str,
                resolved_value=abs_str,
                resolution_method=ResolutionMethod.DETERMINISTIC,
            ))
    except (ValueError, TypeError):
        pass  # ValidationNode will handle

    # ── 3. Date format recovery (all CSVs) ───────────────────────────────────
    date_str = str(row.get("transaction_date", "")).strip()
    if date_str:
        recovered_date = _normalize_date(date_str)
        if recovered_date != date_str:
            row["transaction_date"] = recovered_date
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="transaction_date",
                code=ErrorCode.INVALID_FORMAT,
                message=f"Date format '{date_str}' normalized to ISO-8601 '{recovered_date}'",
                severity=Severity.WARNING,
                original_value=date_str,
                resolved_value=recovered_date,
                resolution_method=ResolutionMethod.DETERMINISTIC,
            ))

    # ── 4. Currency alias mapping ────────────────────────────────────────────
    currency = str(row.get("currency", "")).strip()
    if currency:
        upper = currency.upper()
        if upper in ISO_4217:
            row["currency"] = upper  # silent case fix
        else:
            alias = CURRENCY_ALIASES.get(currency.lower())
            if alias:
                row["currency"] = alias
                warnings.append(RowError(
                    job_id=job_id, row_number=row_number, field="currency",
                    code=ErrorCode.UNMAPPABLE_VALUE,
                    message=f"Currency '{currency}' mapped to '{alias}' by rule",
                    severity=Severity.WARNING,
                    original_value=currency,
                    resolved_value=alias,
                    resolution_method=ResolutionMethod.DETERMINISTIC,
                ))

    # ── 5. cost_type alias mapping ───────────────────────────────────────────
    cost_type = str(row.get("cost_type", "")).strip()
    if cost_type:
        alias = COST_TYPE_ALIASES.get(cost_type.lower())
        if alias:
            row["cost_type"] = alias
            if alias != cost_type.upper():
                warnings.append(RowError(
                    job_id=job_id, row_number=row_number, field="cost_type",
                    code=ErrorCode.UNMAPPABLE_VALUE,
                    message=f"Cost type '{cost_type}' mapped to '{alias}' by rule",
                    severity=Severity.WARNING,
                    original_value=cost_type,
                    resolved_value=alias,
                    resolution_method=ResolutionMethod.DETERMINISTIC,
                ))

    # ── 6. counterparty_role alias mapping ───────────────────────────────────
    role = str(row.get("counterparty_role", "")).strip()
    if role:
        alias = COUNTERPARTY_ROLE_ALIASES.get(role.lower())
        if alias:
            row["counterparty_role"] = alias
            if alias != role.upper():
                warnings.append(RowError(
                    job_id=job_id, row_number=row_number, field="counterparty_role",
                    code=ErrorCode.UNMAPPABLE_VALUE,
                    message=f"Counterparty role '{role}' mapped to '{alias}' by rule",
                    severity=Severity.WARNING,
                    original_value=role,
                    resolved_value=alias,
                    resolution_method=ResolutionMethod.DETERMINISTIC,
                ))

    return row, warnings
