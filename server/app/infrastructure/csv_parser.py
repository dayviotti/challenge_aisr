import csv
import os
import re
from datetime import datetime
from typing import Any

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")

# Messy CSV uses completely different column names — map to canonical names
MESSY_COLUMN_MAP = {
    "ID": "source_id",
    "Date": "transaction_date",
    "CurrencyCode": "currency",
    "Amount": "amount",
    "Details": "description",
    "Vendor/Client": "counterparty_name",
    "CUIT-CUIL": "counterparty_tax_id",
    "Mail": "counterparty_email",
    "Type": "counterparty_role",
    "CostOrExpense": "cost_type",
    "Extra_JSON": "Extra_JSON",
}


def _parse_messy_amount(s: str) -> str:
    """Normalize Argentine/mixed number formats to a plain decimal string."""
    s = s.strip().strip("\"'")
    if not s:
        return s
    negative = s.startswith("-")
    body = s[1:] if negative else s

    if "," in body and "." in body:
        if body.rfind(",") > body.rfind("."):
            # Argentine: dot = thousands, comma = decimal  e.g. "125.000,00"
            body = body.replace(".", "").replace(",", ".")
        else:
            # US: comma = thousands, dot = decimal  e.g. "1,500.00"
            body = body.replace(",", "")
    elif "," in body:
        body = body.replace(",", ".")
    elif re.search(r"\.\d{3}$", body):
        # Only dots, ending in exactly 3 digits → Argentine thousands separator
        body = body.replace(".", "")

    return f"-{body}" if negative else body


def _parse_messy_date(s: str) -> str:
    """Try multiple date formats; return ISO-8601 or original string if unparseable."""
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%b %d %Y", "%B %d %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s  # passes through; validation will flag it


def _normalize_messy_row(raw: dict[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for src_col, canonical in MESSY_COLUMN_MAP.items():
        row[canonical] = raw.get(src_col, "")

    row["amount"] = _parse_messy_amount(row.get("amount", ""))
    row["transaction_date"] = _parse_messy_date(row.get("transaction_date", ""))
    row["_row_number"] = raw.get("_row_number", 0)
    return row


def parse_csv(csv_type: str) -> list[dict[str, Any]]:
    path = os.path.normpath(os.path.join(DATA_DIR, f"{csv_type}.csv"))
    rows: list[dict[str, Any]] = []
    with open(path, newline="", encoding="utf-8") as f:
        # escapechar='\' handles \" inside quoted fields (used in messy.csv JSON values)
        reader = csv.DictReader(f, escapechar="\\")
        for i, row in enumerate(reader, start=1):
            raw = {"_row_number": i, "_csv_type": csv_type, **dict(row)}
            if csv_type == "messy":
                rows.append(_normalize_messy_row(raw))
            else:
                # clean / invalid already use canonical column names
                rows.append(raw)
    return rows
