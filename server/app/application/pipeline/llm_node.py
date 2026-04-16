from app.domain.record import RowError, ErrorCode, Severity, ResolutionMethod
from app.infrastructure.llm.port import LLMPort, AmbiguityInput, AmbiguityResolution


def _display(value: str | None) -> str:
    return f"'{value}'" if value else "(empty)"


def run_llm_node(
    job_id: str,
    row_number: int,
    ambiguity: AmbiguityInput,
    llm: LLMPort,
) -> tuple[AmbiguityResolution, list[RowError]]:
    try:
        resolution = llm.resolve(ambiguity)
        warnings: list[RowError] = []

        if ambiguity.needs_currency:
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="currency",
                code=ErrorCode.UNMAPPABLE_VALUE,
                message=f"Currency {_display(ambiguity.currency)} resolved via AI → '{resolution.currency}'",
                severity=Severity.WARNING,
                original_value=ambiguity.currency,
                resolved_value=resolution.currency,
                resolution_method=ResolutionMethod.LLM,
            ))
        if ambiguity.needs_cost_type:
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="cost_type",
                code=ErrorCode.UNMAPPABLE_VALUE,
                message=f"Cost type {_display(ambiguity.cost_type)} resolved via AI → '{resolution.cost_type}'",
                severity=Severity.WARNING,
                original_value=ambiguity.cost_type,
                resolved_value=resolution.cost_type,
                resolution_method=ResolutionMethod.LLM,
            ))
        if ambiguity.needs_counterparty_role:
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="counterparty_role",
                code=ErrorCode.UNMAPPABLE_VALUE,
                message=f"Role {_display(ambiguity.counterparty_role)} resolved via AI → '{resolution.counterparty_role}'",
                severity=Severity.WARNING,
                original_value=ambiguity.counterparty_role,
                resolved_value=resolution.counterparty_role,
                resolution_method=ResolutionMethod.LLM,
            ))
        if ambiguity.needs_email:
            warnings.append(RowError(
                job_id=job_id, row_number=row_number, field="counterparty_email",
                code=ErrorCode.INVALID_FORMAT,
                message=f"Email {_display(ambiguity.email)} corrected via AI → {_display(resolution.email)}",
                severity=Severity.WARNING,
                original_value=ambiguity.email,
                resolved_value=resolution.email,
                resolution_method=ResolutionMethod.LLM,
            ))
        return resolution, warnings

    except Exception as exc:
        warnings = []
        field_pairs = [
            ("currency", ambiguity.currency, ambiguity.needs_currency, "UNKNOWN"),
            ("cost_type", ambiguity.cost_type, ambiguity.needs_cost_type, "UNKNOWN"),
            ("counterparty_role", ambiguity.counterparty_role, ambiguity.needs_counterparty_role, "UNKNOWN"),
            ("counterparty_email", ambiguity.email, ambiguity.needs_email, None),
        ]
        for field, orig, needed, fallback_val in field_pairs:
            if needed:
                warnings.append(RowError(
                    job_id=job_id, row_number=row_number, field=field,
                    code=ErrorCode.UNMAPPABLE_VALUE,
                    message=f"AI unavailable ({type(exc).__name__}); {_display(orig)} kept as-is",
                    severity=Severity.WARNING,
                    original_value=orig,
                    resolved_value=fallback_val,
                    resolution_method=ResolutionMethod.FALLBACK,
                ))
        return AmbiguityResolution(
            currency="UNKNOWN" if ambiguity.needs_currency else ambiguity.currency,
            cost_type="UNKNOWN" if ambiguity.needs_cost_type else ambiguity.cost_type,
            counterparty_role="UNKNOWN" if ambiguity.needs_counterparty_role else ambiguity.counterparty_role,
            email=ambiguity.email if ambiguity.needs_email else ambiguity.email,
            model="none",
            rationale="AI unavailable",
        ), warnings
