import json
from typing import Any, Dict

MAX_TOOL_RESULT_CHARS = 12000

def sanitize_tool_result(tool_name: str, result: Dict[str, Any], max_chars: int = MAX_TOOL_RESULT_CHARS) -> Dict[str, Any]:
    """
    Sanitizes and truncates tool results to prevent token overflow.
    Preserves top items and essential error messages.
    """
    if not isinstance(result, dict):
        # Fallback for unexpected types
        return _truncate_string({"status": "unknown", "result": str(result)}, max_chars)

    # 1. Error states are always preserved (if they fit)
    if result.get("status") == "error":
        return _truncate_string(result, max_chars)

    sanitized = {"status": result.get("status", "success")}
    
    # Extract the payload
    payload = result.get("result", result)

    if tool_name in ["detect_anomalies"]:
        if isinstance(payload, dict) and "anomalies" in payload:
            anom_list = payload["anomalies"]
            if isinstance(anom_list, list) and len(anom_list) > 20:
                payload["anomalies"] = anom_list[:20]
                sanitized["truncated_anomalies"] = True

    elif tool_name in ["compare_models", "train_model"]:
        if isinstance(payload, dict) and "models" in payload:
            # We can optionally compress CV folds if needed, but the size bound will handle it
            pass
            
    elif tool_name in ["correlation"]:
        if isinstance(payload, dict) and "correlations" in payload:
            corr_list = payload["correlations"]
            if isinstance(corr_list, list) and len(corr_list) > 20:
                payload["correlations"] = corr_list[:20]
                sanitized["truncated_correlations"] = True
                
    elif tool_name in ["rank_data", "value_counts"]:
        if isinstance(payload, list) and len(payload) > 20:
            payload = payload[:20]
            sanitized["truncated_items"] = True
        elif isinstance(payload, dict):
            keys = list(payload.keys())
            if len(keys) > 20:
                payload = {k: payload[k] for k in keys[:20]}
                sanitized["truncated_items"] = True

    sanitized["result"] = payload
    return _truncate_string(sanitized, max_chars)

def _truncate_string(payload: Dict[str, Any], max_chars: int) -> Dict[str, Any]:
    serialized = json.dumps(payload)
    if len(serialized) > max_chars:
        # Stringify and truncate the payload part explicitly
        return {
            "status": payload.get("status", "success"),
            "result": f"{serialized[:max_chars]}... [TRUNCATED DUE TO SIZE LIMIT]",
            "truncated": True
        }
    return payload
