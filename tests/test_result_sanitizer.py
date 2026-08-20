import pytest
from src.core.result_sanitizer import sanitize_tool_result, MAX_TOOL_RESULT_CHARS

def test_sanitize_normal():
    res = {"status": "success", "result": {"foo": "bar"}}
    sanitized = sanitize_tool_result("tool_X", res)
    assert sanitized == res

def test_sanitize_error():
    res = {"status": "error", "message": "Failed"}
    sanitized = sanitize_tool_result("tool_X", res)
    assert sanitized == res
    
def test_sanitize_truncates_anomalies():
    res = {"status": "success", "result": {"anomalies": list(range(50))}}
    sanitized = sanitize_tool_result("detect_anomalies", res)
    assert len(sanitized["result"]["anomalies"]) == 20
    assert sanitized["truncated_anomalies"] is True

def test_sanitize_truncates_large_payload():
    large_payload = "x" * (MAX_TOOL_RESULT_CHARS + 100)
    res = {"status": "success", "result": {"big": large_payload}}
    sanitized = sanitize_tool_result("tool_X", res)
    
    assert sanitized["truncated"] is True
    assert "TRUNCATED DUE TO SIZE LIMIT" in sanitized["result"]
    assert len(str(sanitized["result"])) <= MAX_TOOL_RESULT_CHARS + 100 # Original limit bounds it loosely
