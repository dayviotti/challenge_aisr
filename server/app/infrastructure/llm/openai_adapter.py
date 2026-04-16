import json
from openai import OpenAI

from app.infrastructure.llm.port import LLMPort, AmbiguityInput, AmbiguityResolution

MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = """You are a financial data normalization assistant.
Given potentially ambiguous, invalid, or empty field values from a financial transaction, resolve them to correct values.
Use ALL provided context (description, counterparty name, tax ID, amount, currency) to make the most accurate inference.

Rules:
- currency: ISO-4217 code (e.g. USD, EUR, ARS, BRL) or UNKNOWN if truly indeterminate
- cost_type:
    COST    = capital expenditure / asset purchase (CAPEX, machinery, equipment)
    EXPENSE = operational spending (OPEX, services, supplies, fees, rent)
    UNKNOWN = cannot determine with confidence
- counterparty_role:
    CUSTOMER = entity that buys from us / pays us / receives our services
    SUPPLIER = entity we buy from / pay / who provides us services
    UNKNOWN  = cannot determine with confidence
- counterparty_email: correct the email if it has an obvious typo (e.g. double @@, missing dot).
    If you cannot infer a valid email, return null.

Respond ONLY with valid JSON. Only include fields requested for resolution.
Always include a "rationale" key with a brief explanation.
Example: {"currency": "ARS", "cost_type": "EXPENSE", "counterparty_email": "soporte@bancorioplata.com", "rationale": "Fixed double @; operational bank fee"}"""


def _build_user_message(inp: AmbiguityInput) -> str:
    lines: list[str] = []
    ctx = inp.context
    if ctx:
        lines.append("Transaction context:")
        if ctx.get("description"):
            lines.append(f'  description: "{ctx["description"]}"')
        if ctx.get("counterparty_name"):
            lines.append(f'  counterparty: "{ctx["counterparty_name"]}"')
        if ctx.get("counterparty_tax_id"):
            lines.append(f'  tax_id: {ctx["counterparty_tax_id"]}')
        if ctx.get("amount"):
            lines.append(f'  amount: {ctx["amount"]}')
        if ctx.get("currency") and not inp.needs_currency:
            lines.append(f'  currency: {ctx["currency"]}')
        lines.append("")
    lines.append("Fields to resolve:")
    if inp.needs_currency:
        val = f'"{inp.currency}"' if inp.currency else '"" (missing — infer from context)'
        lines.append(f"  currency: {val}")
    if inp.needs_cost_type:
        val = f'"{inp.cost_type}"' if inp.cost_type else '"" (missing — infer from context)'
        lines.append(f"  cost_type: {val}")
    if inp.needs_counterparty_role:
        val = f'"{inp.counterparty_role}"' if inp.counterparty_role else '"" (missing — infer from context)'
        lines.append(f"  counterparty_role: {val}")
    if inp.needs_email:
        lines.append(f'  counterparty_email: "{inp.email}" (invalid format — correct the typo if possible)')
    return "\n".join(lines)


class OpenAIAdapter(LLMPort):
    def __init__(self, api_key: str):
        self._client = OpenAI(api_key=api_key)

    def resolve(self, input: AmbiguityInput) -> AmbiguityResolution:
        response = self._client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_message(input)},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )

        usage = response.usage
        data = json.loads(response.choices[0].message.content)

        return AmbiguityResolution(
            currency=data.get("currency") if input.needs_currency else input.currency,
            cost_type=data.get("cost_type") if input.needs_cost_type else input.cost_type,
            counterparty_role=data.get("counterparty_role") if input.needs_counterparty_role else input.counterparty_role,
            email=data.get("counterparty_email") if input.needs_email else input.email,
            model=MODEL,
            rationale=data.get("rationale", ""),
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
        )
