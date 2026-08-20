import json
import time
import uuid
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from src.core.context import AppContext
from src.core.cache import tool_cache
from src.core.result_sanitizer import sanitize_tool_result
from src.llm_client import chat_with_tools
from src.agent.tools_schema import TOOL_FUNCTIONS, TOOL_SCHEMAS

MAX_IDENTICAL_TOOL_CALLS = 2

SAFE_CACHE_TOOLS = {
    "profile_dataset", "run_eda", "analyze_trends", "detect_anomalies",
    "get_suggested_targets", "detect_problem_type", "compare_models",
    "explain_model", "filter_data", "aggregate_data", "rank_data",
    "value_counts", "correlation"
}

@dataclass
class AgentRunState:
    question: str
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    steps: int = 0
    llm_calls: int = 0
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    final_answer: Optional[str] = None
    start_time: float = field(default_factory=time.time)
    termination_reason: Optional[str] = None
    token_usage: Dict[str, Any] = field(default_factory=lambda: {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None})
    
    # New metrics
    cache_hits: int = 0
    cache_misses: int = 0
    cached_tool_calls: int = 0
    uncached_tool_calls: int = 0
    total_llm_calls: int = 0
    total_tool_calls: int = 0
    llm_latency_sec: float = 0.0
    tool_latency_sec: float = 0.0

class DataScientistAgent:
    def __init__(self, max_steps: int = 10):
        self.max_steps = max_steps
        self.system_prompt = """You are an expert Data Scientist.
You have access to tools to analyze datasets and run machine learning models.
You must use these tools to answer the user's question.

CRITICAL INSTRUCTIONS:
1. Numerical claims, statistics, model metrics, and dataset facts MUST be derived entirely from tool outputs.
2. NEVER fabricate, calculate, or invent dataset facts or numerical results.
3. Use the simplest tool that can answer the question. 
   - DO NOT call `profile_dataset` if the user asks a straightforward question (e.g. "top 5 categories by sales"). Go directly to `aggregate_data` or `rank_data`.
4. Do not call multiple tools when one tool is sufficient. Stop as soon as you have the answer.
5. If a tool fails, inspect the error before retrying.
6. Never repeat an identical failed tool call more than twice.
7. Note that tool results may be truncated to save context window. The truncation will be indicated.
"""

    def run(self, question: str, context: AppContext, conversation_history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        state = AgentRunState(question=question)
        
        messages = [{"role": "system", "content": self.system_prompt}]
        
        if conversation_history:
            messages.extend(conversation_history)
            
        messages.append({"role": "user", "content": question})
        
        call_history = {}
        last_errors = {}
        
        while state.steps < self.max_steps:
            state.steps += 1
            state.llm_calls += 1
            state.total_llm_calls += 1
            
            llm_start = time.time()
            try:
                message = chat_with_tools(messages, tools=TOOL_SCHEMAS)
            except Exception as e:
                state.errors.append(str(e))
                reason = "llm_rate_limit" if "rate_limit" in str(e).lower() or "429" in str(e) else "llm_error"
                return self._finalize(state, "error", f"LLM Error: {e}", reason)
            state.llm_latency_sec += (time.time() - llm_start)
                
            if hasattr(message, "_raw_response") and hasattr(message._raw_response, "usage") and message._raw_response.usage:
                usage = message._raw_response.usage
                state.token_usage["prompt_tokens"] = getattr(usage, "prompt_tokens", None)
                state.token_usage["completion_tokens"] = getattr(usage, "completion_tokens", None)
                state.token_usage["total_tokens"] = getattr(usage, "total_tokens", None)
                
            if not getattr(message, "tool_calls", None):
                state.final_answer = message.content
                return self._finalize(state, "success", state.final_answer, "final_answer")
                
            tool_calls_dict = []
            for tc in message.tool_calls:
                tool_calls_dict.append({
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })
            
            messages.append({
                "role": "assistant",
                "tool_calls": tool_calls_dict
            })
            
            for tool_call in message.tool_calls:
                state.total_tool_calls += 1
                tool_name = tool_call.function.name
                
                try:
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                except Exception as e:
                    args = {}
                    
                tool_start_time = time.time()
                is_cache_hit = False
                
                canonical_args = json.dumps(args, sort_keys=True)
                call_key = f"{tool_name}:{canonical_args}"
                call_history[call_key] = call_history.get(call_key, 0) + 1
                
                if call_history[call_key] > MAX_IDENTICAL_TOOL_CALLS:
                    prev_error = last_errors.get(call_key, "Unknown error")
                    raw_result = {
                        "status": "error",
                        "error": {
                            "type": "RepetitionError",
                            "message": f"You have repeated the same tool call multiple times without progress. Previous call failed because: {prev_error}. Choose a different tool, change the arguments, or provide a truthful answer based on available results."
                        }
                    }
                else:
                    if tool_name in TOOL_FUNCTIONS:
                        # Cache Check
                        cached_val = None
                        if tool_name in SAFE_CACHE_TOOLS:
                            cached_val = tool_cache.get(context.dataset_id, tool_name, args)
                            
                        if cached_val is not None:
                            is_cache_hit = True
                            state.cache_hits += 1
                            state.cached_tool_calls += 1
                            raw_result = cached_val
                        else:
                            state.cache_misses += 1
                            state.uncached_tool_calls += 1
                            try:
                                func = TOOL_FUNCTIONS[tool_name]
                                raw_result = func(context, **args)
                                if raw_result.get("status") == "error":
                                    last_errors[call_key] = raw_result.get("error", {}).get("message", str(raw_result))
                                elif tool_name in SAFE_CACHE_TOOLS:
                                    # Cache the successful raw result BEFORE sanitizing
                                    tool_cache.set(context.dataset_id, tool_name, args, raw_result)
                            except TypeError as e:
                                raw_result = {"status": "error", "error": {"type": "ValidationError", "message": f"Invalid arguments for tool {tool_name}: {e}"}}
                                last_errors[call_key] = raw_result["error"]["message"]
                            except Exception as e:
                                raw_result = {"status": "error", "error": {"type": "ExecutionError", "message": str(e)}}
                                last_errors[call_key] = raw_result["error"]["message"]
                    else:
                        state.cache_misses += 1
                        state.uncached_tool_calls += 1
                        raw_result = {"status": "error", "error": {"type": "InvalidTool", "message": f"Tool {tool_name} is not recognized."}}
                        last_errors[call_key] = raw_result["error"]["message"]
                
                duration = round(time.time() - tool_start_time, 3)
                state.tool_latency_sec += duration
                
                # Sanitize result for LLM
                sanitized_result = sanitize_tool_result(tool_name, raw_result)
                
                state.tool_calls.append({
                    "step": state.steps,
                    "tool": tool_name,
                    "arguments": args,
                    "status": sanitized_result.get("status", "error"),
                    "duration_sec": duration,
                    "cache_hit": is_cache_hit,
                    "result": sanitized_result
                })
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": json.dumps(sanitized_result)
                })
                
        state.errors.append("Max steps reached without final answer.")
        return self._finalize(state, "error", "Max iterations reached before answering.", "max_steps")

    def _finalize(self, state: AgentRunState, status: str, answer: str, termination_reason: str) -> Dict[str, Any]:
        end_time = time.time()
        
        successful_tools = sum(1 for tc in state.tool_calls if tc.get("status") == "success")
        failed_tools = len(state.tool_calls) - successful_tools
        
        return {
            "run_id": state.run_id,
            "status": status,
            "answer": answer,
            "steps": state.steps,
            "llm_calls": state.total_llm_calls,
            "tool_calls": state.tool_calls,
            "tool_calls_count": state.total_tool_calls,
            "successful_tool_calls": successful_tools,
            "failed_tool_calls": failed_tools,
            "total_tool_duration_sec": state.tool_latency_sec,
            "total_llm_duration_sec": state.llm_latency_sec,
            "cache_hits": state.cache_hits,
            "cache_misses": state.cache_misses,
            "cached_tool_calls": state.cached_tool_calls,
            "uncached_tool_calls": state.uncached_tool_calls,
            "errors": state.errors,
            "start_time": state.start_time,
            "end_time": end_time,
            "duration_sec": end_time - state.start_time,
            "termination_reason": termination_reason,
            "token_usage": state.token_usage,
            "model_name": "openai/gpt-oss-120b"
        }
