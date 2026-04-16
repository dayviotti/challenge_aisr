from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AmbiguityInput:
    currency: Optional[str]
    cost_type: Optional[str]
    counterparty_role: Optional[str]
    needs_currency: bool
    needs_cost_type: bool
    needs_counterparty_role: bool
    email: Optional[str] = None
    needs_email: bool = False
    context: dict = field(default_factory=dict)


@dataclass
class AmbiguityResolution:
    currency: Optional[str]
    cost_type: Optional[str]
    counterparty_role: Optional[str]
    model: str
    rationale: str
    email: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


class LLMPort(ABC):
    @abstractmethod
    def resolve(self, input: AmbiguityInput) -> AmbiguityResolution:
        ...
