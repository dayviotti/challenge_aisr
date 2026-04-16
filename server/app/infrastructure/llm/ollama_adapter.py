import json
import httpx

from app.infrastructure.llm.port import LLMPort, AmbiguityInput, AmbiguityResolution
from app.infrastructure.llm.openai_adapter import SYSTEM_PROMPT, _build_user_message

MODEL = "llama3.2"


class OllamaAdapter(LLMPort):
    def __init__(self, endpoint: str):
        self._endpoint = endpoint.rstrip("/")

    def resolve(self, input: AmbiguityInput) -> AmbiguityResolution:
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_message(input)},
            ],
            "stream": False,
            "format": "json",
        }

        resp = httpx.post(f"{self._endpoint}/api/chat", json=payload, timeout=60)
        resp.raise_for_status()
        data = json.loads(resp.json()["message"]["content"])

        return AmbiguityResolution(
            currency=data.get("currency") if input.needs_currency else input.currency,
            cost_type=data.get("cost_type") if input.needs_cost_type else input.cost_type,
            counterparty_role=data.get("counterparty_role") if input.needs_counterparty_role else input.counterparty_role,
            email=data.get("counterparty_email") if input.needs_email else input.email,
            model=MODEL,
            rationale=data.get("rationale", ""),
        )
