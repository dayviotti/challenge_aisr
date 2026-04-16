from typing import Any

from app.application.pipeline.validation_node import (
    is_currency_ambiguous,
    is_cost_type_ambiguous,
    is_counterparty_role_ambiguous,
    EMAIL_RE,
)
from app.infrastructure.llm.port import AmbiguityInput


def _email_is_invalid(email: str) -> bool:
    return bool(email) and not EMAIL_RE.match(email)


def needs_llm(row: dict[str, Any], allow_empty: bool = False) -> tuple[bool, AmbiguityInput]:
    """
    Decide whether the LLM is needed and build the resolution request.
    allow_empty=True: also flags missing currency/cost_type/role for inference.
    Email is always checked — an invalid format is always routed to the LLM.
    """
    currency = str(row.get("currency", "")).strip()
    cost_type = str(row.get("cost_type", "")).strip()
    counterparty_role = str(row.get("counterparty_role", "")).strip()
    email = str(row.get("counterparty_email", "")).strip()

    if allow_empty:
        needs_currency = not currency or is_currency_ambiguous(currency)
        needs_cost_type = not cost_type or is_cost_type_ambiguous(cost_type)
        needs_counterparty_role = not counterparty_role or is_counterparty_role_ambiguous(counterparty_role)
    else:
        needs_currency = bool(currency) and is_currency_ambiguous(currency)
        needs_cost_type = bool(cost_type) and is_cost_type_ambiguous(cost_type)
        needs_counterparty_role = bool(counterparty_role) and is_counterparty_role_ambiguous(counterparty_role)

    # Invalid email is always routed to LLM regardless of CSV type
    needs_email = _email_is_invalid(email)

    use_llm = needs_currency or needs_cost_type or needs_counterparty_role or needs_email

    context = {
        "description": str(row.get("description", "")).strip() or None,
        "counterparty_name": str(row.get("counterparty_name", "")).strip() or None,
        "counterparty_tax_id": str(row.get("counterparty_tax_id", "")).strip() or None,
        "amount": str(row.get("amount", "")).strip() or None,
        "currency": currency or None,
    }

    return use_llm, AmbiguityInput(
        currency=currency or None,
        cost_type=cost_type or None,
        counterparty_role=counterparty_role or None,
        needs_currency=needs_currency,
        needs_cost_type=needs_cost_type,
        needs_counterparty_role=needs_counterparty_role,
        email=email or None,
        needs_email=needs_email,
        context=context,
    )
