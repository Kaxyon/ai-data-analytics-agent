import uuid
import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import joinedload, Session
from app.db.database import SessionLocal
from app.db.models import Run, ToolCall
from app.schemas.runs import RunStatus
from app.core.config import settings

class RunStore:
    def create_run(self, conversation_id: str, dataset_id: str, question: str, db: Session, idempotency_key: Optional[str] = None) -> str:
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        
        db_run = Run(
            id=run_id,
            idempotency_key=idempotency_key,
            conversation_id=conversation_id,
            dataset_id=dataset_id,
            question=question,
            status=RunStatus.QUEUED.value,
            created_at=datetime.datetime.utcnow()
        )
        db.add(db_run)
        db.flush()
            
        return run_id

    def get_run(self, run_id: str, db: Session) -> Optional[Dict[str, Any]]:
        run = db.query(Run).options(joinedload(Run.tool_calls)).filter(Run.id == run_id).first()
        if not run:
            return None
            
        tool_calls = []
        for tc in run.tool_calls:
            tool_calls.append({
                "step": tc.step,
                "tool": tc.tool_name,
                "arguments": tc.arguments_json,
                "status": tc.status,
                "result": tc.result_json,
                "duration_sec": tc.duration_sec,
                "cache_hit": tc.cache_hit
            })
            
        return {
            "run_id": run.id,
            "conversation_id": run.conversation_id,
            "dataset_id": run.dataset_id,
            "question": run.question,
            "status": run.status,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "started_at": run.start_time.isoformat() if run.start_time else None,
            "completed_at": run.end_time.isoformat() if run.end_time else None,
            "answer": run.answer,
            "error": run.error_json,
            "steps": run.steps,
            "tool_calls": tool_calls,
            "duration_sec": run.duration_sec,
            "termination_reason": run.termination_reason,
            "cache_hits": run.cache_hits,
            "cache_misses": run.cache_misses,
            "total_tool_duration_sec": run.total_tool_duration_sec,
            "total_llm_duration_sec": run.total_llm_duration_sec
        }

    def update_status(self, run_id: str, status: RunStatus, db: Session):
        run = db.query(Run).filter(Run.id == run_id).first()
        if run:
            run.status = status.value
            if status == RunStatus.RUNNING:
                run.start_time = datetime.datetime.utcnow()
            db.flush()

    def complete_run(self, run_id: str, agent_result: Dict[str, Any], db: Session):
        run = db.query(Run).filter(Run.id == run_id).first()
        if run:
            run.status = RunStatus.COMPLETED.value
            run.end_time = datetime.datetime.utcnow()
            run.answer = agent_result.get("answer")
            run.steps = agent_result.get("llm_calls", agent_result.get("steps", 0))
            run.duration_sec = agent_result.get("duration_sec")
            run.termination_reason = agent_result.get("termination_reason")
            run.cache_hits = agent_result.get("cache_hits")
            run.cache_misses = agent_result.get("cache_misses")
            run.total_tool_duration_sec = agent_result.get("total_tool_duration_sec")
            run.total_llm_duration_sec = agent_result.get("total_llm_duration_sec")
            run.successful_tool_calls = agent_result.get("successful_tool_calls", 0)
            run.failed_tool_calls = agent_result.get("failed_tool_calls", 0)
            
            # Token usage
            tokens = agent_result.get("token_usage", {})
            run.prompt_tokens = tokens.get("prompt_tokens")
            run.completion_tokens = tokens.get("completion_tokens")
            run.total_tokens = tokens.get("total_tokens")
            
            # Save tool calls
            tcs = agent_result.get("tool_calls", [])
            for tc in tcs:
                db_tc = ToolCall(
                    run_id=run.id,
                    step=tc.get("step"),
                    tool_name=tc.get("tool"),
                    arguments_json=tc.get("arguments"),
                    status=tc.get("status"),
                    result_json=tc.get("result"),
                    duration_sec=tc.get("duration_sec"),
                    cache_hit=tc.get("cache_hit", False),
                    created_at=datetime.datetime.utcnow()
                )
                db.add(db_tc)
                
            db.flush()

    def fail_run(self, run_id: str, error_type: str, error_message: str, db: Session):
        run = db.query(Run).filter(Run.id == run_id).first()
        if run:
            run.status = RunStatus.FAILED.value
            run.end_time = datetime.datetime.utcnow()
            run.error_json = {"type": error_type, "message": error_message}
            db.flush()

    def has_active_run(self, conversation_id: str, db: Session) -> bool:
        count = db.query(Run).filter(
            Run.conversation_id == conversation_id,
            Run.status.in_([RunStatus.QUEUED.value, RunStatus.RUNNING.value])
        ).count()
        return count > 0

    def global_active_run_count(self, db: Session) -> int:
        return db.query(Run).filter(
            Run.status.in_([RunStatus.QUEUED.value, RunStatus.RUNNING.value])
        ).count()

    def get_run_by_idempotency_key(self, idempotency_key: str, db: Session) -> Optional[Dict[str, Any]]:
        run = db.query(Run).filter(Run.idempotency_key == idempotency_key).first()
        if run:
            return self.get_run(run.id, db)
        return None

run_store = RunStore()
