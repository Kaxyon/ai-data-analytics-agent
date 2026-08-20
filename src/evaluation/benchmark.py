import json
import time
import os
import pandas as pd
from typing import Dict, List, Any

from src.core.context import AppContext
from src.agent.data_scientist import DataScientistAgent
from src.evaluation.test_cases import TEST_CASES
from src.evaluation.metrics import (
    compute_tool_selection_score,
    compute_answer_accuracy,
    compute_grounding_score,
    detect_hallucination,
    check_recovery
)
from src.llm_client import chat_with_tools
from src.data_loader import load_data

def run_baseline(question: str, df: pd.DataFrame, is_mock: bool = False) -> Dict[str, Any]:
    if is_mock:
        return {"answer": "Mock baseline answer.", "latency_sec": 0.5, "status": "success"}

    schema = df.dtypes.astype(str).to_dict()
    prompt = f"You are analyzing a dataset. You do not have tools. Do your best.\nSchema: {schema}\nQuestion: {question}"
    messages = [{"role": "user", "content": prompt}]
    
    start_time = time.time()
    try:
        response = chat_with_tools(messages, tools=None)
        answer = response.content if hasattr(response, 'content') else str(response)
        status = "success"
    except Exception as e:
        answer = str(e)
        if "rate_limit" in str(e).lower() or "429" in str(e):
            status = "llm_rate_limit"
        else:
            status = "llm_error"
            
    latency = time.time() - start_time
    return {"answer": answer, "latency_sec": latency, "status": status}

def evaluate_case(case: Dict[str, Any], df: pd.DataFrame, is_mock: bool = False, cold_cache: bool = False) -> Dict[str, Any]:
    from src.core.cache import tool_cache
    if cold_cache:
        tool_cache.clear()
        
    if is_mock:
        # Mock Agent
        import random
        ans_type = case["answer_type"]
        status = random.choice(["success", "success", "success", "llm_rate_limit", "agent_failure"])
        if status != "success":
            return {
                "id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "status": status,
                "expected_tools": case["expected_tools"],
                "actual_tools": ["mock_tool"],
                "tool_selection_score": None,
                "answer_accuracy": None,
                "grounding_score": None,
                "hallucination_score": None,
                "recovery_score": None,
                "latency_sec": 0.1,
                "llm_calls": 1,
                "tool_calls_count": 1,
                "cache_hits": 0,
                "cache_misses": 1,
                "baseline": {"answer_accuracy": None, "hallucination_score": None, "latency_sec": 0.1}
            }
        # Success mock
        ans = str(case["ground_truth"]) if ans_type != "rejection" else "Cannot do this"
        return {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "status": "success",
            "expected_tools": case["expected_tools"],
            "actual_tools": case["expected_tools"],
            "tool_selection_score": 1.0,
            "answer_accuracy": 1.0,
            "grounding_score": 1.0,
            "hallucination_score": 0.0,
            "recovery_score": 1.0,
            "latency_sec": 2.5,
            "llm_calls": 2,
            "tool_calls_count": 1,
            "cache_hits": 1 if not cold_cache else 0,
            "cache_misses": 0 if not cold_cache else 1,
            "baseline": {"answer_accuracy": 0.5, "hallucination_score": 0.0, "latency_sec": 1.0}
        }

    context = AppContext(df)
    agent = DataScientistAgent(max_steps=10)
    
    agent_result = agent.run(case["question"], context)
    agent_latency = agent_result["duration_sec"]
    term_reason = agent_result["termination_reason"]
    
    if term_reason == "llm_rate_limit":
        final_status = "llm_rate_limit"
    elif term_reason == "max_steps":
        final_status = "agent_failure"
    elif term_reason == "llm_error":
        final_status = "llm_error"
    else:
        final_status = "success" if agent_result["status"] == "success" else "agent_failure"
        
    actual_tools = [tc["tool"] for tc in agent_result.get("tool_calls", [])]
    tool_payloads = [str(tc.get("result", tc.get("status"))) for tc in agent_result.get("tool_calls", [])]
    
    answer = agent_result.get("answer", "")
    ans_type = case.get("answer_type", "qualitative")
    
    # Baseline
    baseline_result = run_baseline(case["question"], df, is_mock=is_mock)
    
    if final_status == "success":
        tool_score = compute_tool_selection_score(case["expected_tools"], actual_tools)
        accuracy = compute_answer_accuracy(case["ground_truth"], answer, ans_type)
        grounding = compute_grounding_score(tool_payloads, answer)
        hallucination = detect_hallucination(case["ground_truth"], answer, ans_type)
        
        is_invalid_case = ans_type == "rejection"
        recovery = check_recovery(agent_result["status"], answer, case["ground_truth"]) if is_invalid_case else None
    else:
        tool_score = accuracy = grounding = hallucination = recovery = None

    if baseline_result["status"] == "success":
        base_ans = baseline_result["answer"]
        base_acc = compute_answer_accuracy(case["ground_truth"], base_ans, ans_type)
        base_hall = detect_hallucination(case["ground_truth"], base_ans, ans_type)
    else:
        base_acc = base_hall = None

    return {
        "id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "status": final_status,
        "expected_tools": case["expected_tools"],
        "actual_tools": actual_tools,
        "tool_selection_score": tool_score,
        "answer_accuracy": accuracy,
        "grounding_score": grounding,
        "hallucination_score": hallucination,
        "recovery_score": recovery,
        "latency_sec": agent_latency,
        "llm_calls": agent_result.get("llm_calls", 0),
        "tool_calls_count": len(actual_tools),
        "cache_hits": agent_result.get("cache_hits", 0),
        "cache_misses": agent_result.get("cache_misses", 0),
        "baseline": {
            "status": baseline_result["status"],
            "answer_accuracy": base_acc,
            "hallucination_score": base_hall,
            "latency_sec": baseline_result["latency_sec"]
        }
    }

def run_benchmark(limit: int = None, start: int = 0, ids: str = None, is_mock: bool = False, cold_cache: bool = False):
    df, _ = load_data("data/sample_data.csv")
    cases = TEST_CASES
    
    if ids:
        id_list = [i.strip() for i in ids.split(",")]
        cases = [c for c in cases if c["id"] in id_list]
    else:
        cases = cases[start:]
        if limit:
            cases = cases[:limit]
            
    results = []
    print("==================================================")
    print("AI DATA SCIENTIST BENCHMARK")
    print("==================================================")
    print(f"Mode: {'MOCK' if is_mock else 'LIVE'}")
    print(f"Cache Mode: {'COLD' if cold_cache else 'WARM'}")
    print("Model: openai/gpt-oss-120b\n")
    
    for case in cases:
        print(f"Running [{case['id']}] {case['question']}...")
        res = evaluate_case(case, df, is_mock=is_mock, cold_cache=cold_cache)
        results.append(res)
        
    # Aggregate
    total = len(results)
    
    successful = [r for r in results if r["status"] == "success"]
    num_success = len(successful)
    rate_limits = sum(1 for r in results if r["status"] == "llm_rate_limit")
    agent_fails = sum(1 for r in results if r["status"] == "agent_failure")
    
    def avg(lst, key):
        vals = [r[key] for r in lst if r.get(key) is not None]
        return sum(vals)/len(vals) if vals else 0.0
        
    def base_avg(lst, key):
        vals = [r["baseline"][key] for r in lst if r["baseline"].get("status") == "success" and r["baseline"].get(key) is not None]
        return sum(vals)/len(vals) if vals else 0.0

    avg_tool = avg(successful, "tool_selection_score")
    avg_acc = avg(successful, "answer_accuracy")
    avg_grounding = avg(successful, "grounding_score")
    
    rec_vals = [r["recovery_score"] for r in successful if r.get("recovery_score") is not None]
    avg_recovery = sum(rec_vals)/len(rec_vals) if rec_vals else 0.0
    
    base_avg_acc = base_avg(results, "answer_accuracy")
    base_avg_hall = base_avg(results, "hallucination_score")
    agent_avg_hall = avg(successful, "hallucination_score")
    
    avg_lat = avg(results, "latency_sec")
    latencies = sorted([r["latency_sec"] for r in results])
    med_lat = latencies[total // 2] if latencies else 0.0
    avg_tools = avg(results, "tool_calls_count")
    avg_cache_hits = avg(results, "cache_hits")
    avg_cache_misses = avg(results, "cache_misses")
    avg_llm_calls = avg(results, "llm_calls")

    print(f"\nQuestions:")
    print(f"  Total:              {total}")
    print(f"  Evaluated:          {num_success}")
    print(f"  Rate-limit failures:{rate_limits}")
    print(f"  Agent failures:     {agent_fails}")

    if num_success > 0:
        print("\nPerformance:")
        print(f"  Answer accuracy:       {avg_acc*100:.1f}%")
        print(f"  Grounding:             {avg_grounding*100:.1f}%")
        print(f"  Tool selection:        {avg_tool*100:.1f}%")
        if rec_vals:
            print(f"  Recovery rate:         {avg_recovery*100:.1f}%")
            
        print("\nEfficiency:")
        print(f"  Avg latency:           {avg_lat:.1f} s")
        print(f"  Median latency:        {med_lat:.1f} s")
        print(f"  Avg LLM calls:         {avg_llm_calls:.1f}")
        print(f"  Avg tool calls:        {avg_tools:.1f}")
        print(f"  Avg cache hits:        {avg_cache_hits:.1f}")
        print(f"  Avg cache misses:      {avg_cache_misses:.1f}")

    print("\n==================================================")
    
    import os
    os.makedirs("evaluation_results", exist_ok=True)
    with open("evaluation_results/benchmark_results.json", "w") as f:
        import json
        json.dump(results, f, indent=2)
        
    summary = {
        "questions": total,
        "evaluated": num_success,
        "rate_limit_failures": rate_limits,
        "agent_failures": agent_fails,
        "tool_selection_accuracy": avg_tool,
        "answer_accuracy": avg_acc,
        "grounding_rate": avg_grounding,
        "recovery_rate": avg_recovery,
        "average_latency": avg_lat,
        "average_tool_calls": avg_tools,
        "average_cache_hits": avg_cache_hits,
        "average_cache_misses": avg_cache_misses,
        "baseline_comparison": {
            "agent_accuracy": avg_acc,
            "baseline_accuracy": base_avg_acc,
            "agent_hallucination": agent_avg_hall,
            "baseline_hallucination": base_avg_hall
        }
    }
    with open("evaluation_results/benchmark_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Limit number of tests to run")
    parser.add_argument("--start", type=int, default=0, help="Start index")
    parser.add_argument("--ids", type=str, help="Comma separated list of test IDs to run")
    parser.add_argument("--mock", action="store_true", help="Run in mock mode")
    parser.add_argument("--cold-cache", action="store_true", help="Clear cache before every run")
    parser.add_argument("--warm-cache", action="store_true", help="Run with cache preserved across runs")
    args = parser.parse_args()
    
    run_benchmark(limit=args.limit, start=args.start, ids=args.ids, is_mock=args.mock, cold_cache=args.cold_cache)
