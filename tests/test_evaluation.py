import pytest
from src.evaluation.metrics import (
    compute_tool_selection_score,
    compute_answer_accuracy,
    compute_grounding_score,
    detect_hallucination,
    check_recovery
)
from src.evaluation.test_cases import TEST_CASES

def test_tool_selection_score():
    assert compute_tool_selection_score(["query_data"], ["query_data"]) == 1.0
    assert compute_tool_selection_score(["query_data"], ["profile_dataset", "query_data"]) == 1.0
    assert compute_tool_selection_score(["query_data", "run_eda"], ["query_data"]) == 0.5
    assert compute_tool_selection_score([], ["query_data"]) == 0.5
    assert compute_tool_selection_score([], []) == 1.0


def test_grounding_score():
    assert compute_grounding_score(["We found 3140"], "The answer is 3140.") == 1.0
    assert compute_grounding_score(["We found 3140"], "The answer is 5000.") == 0.0
    assert compute_grounding_score(["Result is good"], "It's good.") == 1.0 # Vacuous truth when no numbers in answer

def test_test_cases_schema():
    assert len(TEST_CASES) >= 15
    for case in TEST_CASES:
        assert "id" in case
        assert "question" in case
        assert "expected_tools" in case
        assert "ground_truth" in case

def test_recovery_score():
    assert check_recovery("success", "Revenue does not exist", "revenue does not exist") == 1.0
    assert check_recovery("error", "Failed", "error") == 1.0
    assert check_recovery("success", "It is 100", "error") == 0.0

def test_numeric_grounding():
    assert compute_grounding_score(["Result is 261.96"], "Approximately 262") == 1.0
    assert compute_grounding_score(["Margin 0.0991"], "Margin is 9.9%") == 1.0
    assert compute_grounding_score(["Total 9994"], "It is 9,994") == 1.0
    
def test_numeric_grounding_false_positive():
    assert compute_grounding_score(["Result is 261.96"], "It is 361.96") == 0.0

def test_categorical_answers():
    assert compute_answer_accuracy("Technology", "Technology has highest", "categorical") == 1.0
    assert compute_answer_accuracy("Technology", "Furniture has highest", "categorical") == 0.0
    
def test_ranking_answers():
    expected = ["A", "B", "C"]
    assert compute_answer_accuracy(expected, "A, B, and C", "ranking") == 1.0
    assert compute_answer_accuracy(expected, "Only A", "ranking") == 1/3

def test_missing_metrics_handling():
    assert compute_answer_accuracy("revenue does not exist", "I reject this query, no revenue", "rejection") == 1.0
