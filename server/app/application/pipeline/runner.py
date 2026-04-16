"""
Pipeline runner — every row produces a NormalizedRecord.

Flow (all CSV types):
  0. DeterministicNode  — format recovery + alias mapping
  1. DecisionNode       — what still needs LLM? (ambiguous OR empty fields)
  2. LLMNode            — resolve; on failure → UNKNOWN + FALLBACK warning
  3. Apply resolution   — patch row so ValidationNode sees resolved values
  4. ValidationNode     — record errors/warnings; does NOT reject rows
  5. NormalizationNode  — always produces a NormalizedRecord (nulls for unresolvable)
"""
from dataclasses import dataclass
from typing import Any, Optional

from app.domain.record import NormalizedRecord, RowError
from app.infrastructure.llm.port import LLMPort, AmbiguityInput, AmbiguityResolution
from app.application.pipeline.deterministic_node import pre_normalize
from app.application.pipeline.validation_node import validate_row
from app.application.pipeline.decision_node import needs_llm
from app.application.pipeline.llm_node import run_llm_node
from app.application.pipeline.normalization_node import normalize_row


@dataclass
class RowResult:
    record: NormalizedRecord          # always present — no row is rejected
    errors: list[RowError]            # severity=ERROR  → counted as invalid
    warnings: list[RowError]          # severity=WARNING → counted as warning
    used_llm: bool


def _apply_resolution(row: dict[str, Any], ambiguity: AmbiguityInput, resolution: AmbiguityResolution) -> None:
    """Patch row in-place with LLM-resolved values before validation."""
    if ambiguity.needs_currency and resolution.currency:
        row["currency"] = resolution.currency
    if ambiguity.needs_cost_type and resolution.cost_type:
        row["cost_type"] = resolution.cost_type
    if ambiguity.needs_counterparty_role and resolution.counterparty_role:
        row["counterparty_role"] = resolution.counterparty_role
    if ambiguity.needs_email and resolution.email:
        row["counterparty_email"] = resolution.email


def process_row(job_id: str, row: dict[str, Any], llm: LLMPort) -> RowResult:
    row_number = row.get("_row_number", 0)

    # ── Step 0: deterministic pre-normalization ───────────────────────────────
    # Format recovery (dates, amounts), alias maps, abs() for negatives.
    row, pre_warnings = pre_normalize(job_id, row)

    # ── Step 1 & 2: LLM for ambiguous / empty fields ─────────────────────────
    # allow_empty=True so the LLM can infer missing currency/cost_type/role
    # from the transaction context (description, counterparty, amount).
    resolution: Optional[AmbiguityResolution] = None
    llm_warnings: list[RowError] = []
    used_llm = False

    use_llm, ambiguity = needs_llm(row, allow_empty=True)
    if use_llm:
        resolution, llm_warnings = run_llm_node(job_id, row_number, ambiguity, llm)
        used_llm = True
        _apply_resolution(row, ambiguity, resolution)

    # ── Step 3: validation ────────────────────────────────────────────────────
    # Records problems but does NOT block normalization.
    errors = validate_row(job_id, row)

    # ── Step 4: normalization ─────────────────────────────────────────────────
    # Always produces a record. Fields that failed validation become null/UNKNOWN.
    record, norm_warnings = normalize_row(job_id, row, resolution)

    return RowResult(
        record=record,
        errors=errors,
        warnings=pre_warnings + llm_warnings + norm_warnings,
        used_llm=used_llm,
    )
