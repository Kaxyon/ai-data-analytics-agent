import re
import math

def compute_tool_selection_score(expected_tools, actual_tools):
    if not expected_tools:
        return 1.0 if not actual_tools else 0.5
    matched = set(expected_tools).intersection(set(actual_tools))
    return len(matched) / len(set(expected_tools))

def _extract_numbers(text):
    text = text.replace("$", " ").replace("€", " ").replace("£", " ")
    matches = re.findall(r'(?:\b|(?<=\s))[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?:[eE][-+]?\d+)?%?(?:\b|(?=\s|$))|(?:\b|(?<=\s))[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?(?:\b|(?=\s|$))', text)
    nums = []
    for m in matches:
        is_pct = '%' in m
        s = m.replace(',', '').replace('%', '')
        try:
            val = float(s)
            if is_pct:
                val = val / 100.0
            nums.append(val)
        except ValueError:
            pass
    return nums

def _match_number(target, candidates, rtol=0.01, atol=1e-5):
    for c in candidates:
        if math.isclose(target, c, rel_tol=rtol, abs_tol=atol):
            return True
        # Also check rounded integers (e.g. 261.96 -> 262)
        if math.isclose(round(target), c, rel_tol=rtol, abs_tol=atol):
            return True
    return False

def compute_answer_accuracy(expected, answer, answer_type):
    if not answer:
        return 0.0
    ans_lower = answer.lower()
    
    if answer_type == "numeric":
        if isinstance(expected, dict):
            # Check if values exist
            ans_nums = _extract_numbers(answer)
            hits = sum(1 for v in expected.values() if _match_number(v, ans_nums))
            return hits / len(expected) if expected else 1.0
        elif isinstance(expected, (int, float)):
            ans_nums = _extract_numbers(answer)
            return 1.0 if _match_number(expected, ans_nums) else 0.0
        elif isinstance(expected, dict) and "rows" in expected:
            # Special case for A1
            ans_nums = _extract_numbers(answer)
            hits = sum(1 for v in expected.values() if _match_number(v, ans_nums))
            return hits / len(expected)
            
    if answer_type == "categorical":
        if isinstance(expected, list):
            hits = sum(1 for item in expected if str(item).lower() in ans_lower)
            return hits / len(expected) if expected else 1.0
        elif isinstance(expected, str):
            keywords = [k for k in expected.lower().split() if len(k) > 2]
            if not keywords: return 1.0
            hits = sum(1 for kw in keywords if kw in ans_lower)
            return hits / len(keywords)
            
    if answer_type == "ranking":
        if isinstance(expected, list):
            hits = sum(1 for item in expected if str(item).lower() in ans_lower)
            return hits / len(expected) if expected else 1.0
            
    if answer_type == "qualitative":
        if isinstance(expected, str):
            keywords = [k for k in expected.lower().split() if len(k) > 2]
            if not keywords: return 1.0
            hits = sum(1 for kw in keywords if kw in ans_lower)
            return hits / len(keywords)
            
    if answer_type == "rejection":
        return check_recovery("success", answer, expected) # use recovery logic
        
    return 0.0

def compute_grounding_score(tool_payloads_str, answer):
    if not answer:
        return 0.0
        
    # Extract numbers from answer
    ans_nums = _extract_numbers(answer)
    # Ignore small integers (1-10) often used for formatting "top 5"
    ans_nums = [n for n in ans_nums if not (n.is_integer() and 0 <= n <= 10)]
    
    if not ans_nums:
        return 1.0
        
    tool_text = " ".join(tool_payloads_str)
    tool_nums = _extract_numbers(tool_text)
    
    matched = sum(1 for num in ans_nums if _match_number(num, tool_nums))
    return matched / len(ans_nums)

def check_recovery(status, answer, expected):
    if status == "error":
        return 1.0
    ans_lower = str(answer).lower()
    reject_keywords = ["error", "does not exist", "cannot", "reject", "not valid", "not found", "no such"]
    if any(k in ans_lower for k in reject_keywords):
        return 1.0
    return 0.0

def detect_hallucination(expected, answer, answer_type):
    acc = compute_answer_accuracy(expected, answer, answer_type)
    if acc < 0.3:
        return 1.0
    return 0.0
