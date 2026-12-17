from src.evaluator import evaluate_extraction

def test_perfect_extraction():
    expected = {
        "term_months": 24,
        "annual_value_usd": 120000,
        "termination_notice_days": 60,
        "liability_cap_months": 12,
        "governing_law": "France",
    }
    predicted = {
        "term_months": 24,
        "annual_value_usd": 120000.0,
        "termination_notice_days": 60,
        "liability_cap_months": 12.0,
        "governing_law": "france",
        "complexity_tier": "standard",
    }
    result = evaluate_extraction(predicted, expected)
    assert result["schema_valid"] is True
    assert result["field_accuracy"] == 1.0
    assert result["critical_accuracy"] == 1.0


def test_partial_match_and_critical_clause():
    expected = {
        "term_months": 36,
        "annual_value_usd": 240000,
        "termination_notice_days": 90,
        "liability_cap_months": 6,
        "governing_law": "England and Wales",
    }
    predicted = {
        "term_months": 36,
        "annual_value_usd": 240000,
        "termination_notice_days": 30,
        "liability_cap_months": 6,
        "governing_law": "England and Wales",
    }
    result = evaluate_extraction(predicted, expected)
    assert result["schema_valid"] is True
    assert result["field_accuracy"] == 0.8
    assert result["critical_accuracy"] == 0.5


def test_invalid_schema():
    expected = {
        "term_months": 12,
        "annual_value_usd": 60000,
        "termination_notice_days": 30,
        "liability_cap_months": 12,
        "governing_law": "Germany",
    }
    invalid_predicted = {
        "term_months": -5,
        "annual_value_usd": 60000,
    }
    result = evaluate_extraction(invalid_predicted, expected)
    assert result["schema_valid"] is False
    assert result["field_accuracy"] == 0.0
