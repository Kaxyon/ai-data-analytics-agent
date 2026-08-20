from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from enum import Enum

class RunStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class RunResponse(BaseModel):
    run_id: str
    conversation_id: str
    dataset_id: str
    question: str
    status: RunStatus
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    answer: Optional[str]
    error: Optional[Dict[str, str]]
    steps: int
    tool_calls: List[Dict[str, Any]]
    duration_sec: Optional[float]
    termination_reason: Optional[str]
    cache_hits: Optional[int]
    cache_misses: Optional[int]
    total_tool_duration_sec: Optional[float]
    total_llm_duration_sec: Optional[float]
