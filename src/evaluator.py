from typing import Any
from pydantic import ValidationError
from src.schemas import ContractExtraction

def evaluate_extraction(raw_output: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = ContractExtraction.model_validate(raw_output)
    except ValidationError as exc:
        return {
            "schema_valid": False,
            "validation_error": str(exc),
            "field_accuracy": 0.0,
            "critical_accuracy": 0.0,
        }

    predicted = parsed.model_dump()
    fields = [
        "term_months",
        "annual_value_usd",
        "termination_notice_days",
        "liability_cap_months",
        "governing_law",
    ]
    critical_fields = ["termination_notice_days", "liability_cap_months"]

    matches = {
        field: _values_match(predicted.get(field), expected.get(field))
        for field in fields
    }

    field_accuracy = sum(matches.values()) / len(fields)
    critical_accuracy = sum(matches[f] for f in critical_fields) / len(critical_fields)

    return {
        "schema_valid": True,
        "validation_error": None,
        "field_accuracy": round(field_accuracy, 4),
        "critical_accuracy": round(critical_accuracy, 4),
        "field_matches": matches,
    }

def _values_match(actual: Any, expected: Any) -> bool:
    if isinstance(actual, str) and isinstance(expected, str):
        return actual.strip().lower() == expected.strip().lower()
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return abs(float(actual) - float(expected)) < 1e-6
    return actual == expected
