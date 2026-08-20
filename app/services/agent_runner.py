import time
import asyncio
from typing import Optional

from app.services.run_store import run_store
from app.services.dataset_store import dataset_store
from app.services.conversation_store import conversation_store
from src.agent.data_scientist import DataScientistAgent
from app.schemas.runs import RunStatus
from app.db import database

from app.core.logger import logger

def execute_agent_run(run_id: str):
    """
    Background executor for agent runs.
    Pulls required data, executes the agent, and updates stores.
    """
    from app.db import database
    print("EXECUTING AGENT RUN. Engine:", database.engine.url)
    with database.SessionLocal() as db:
        run_data = run_store.get_run(run_id, db)
        if not run_data:
            return

        logger.info(f"run_id={run_id} status=running")
        run_store.update_status(run_id, RunStatus.RUNNING, db)
        db.commit()

        try:
            dataset_id = run_data["dataset_id"]
            conversation_id = run_data["conversation_id"]
            question = run_data["question"]
            
            ctx = dataset_store.get(dataset_id, db)
            if not ctx:
                logger.error(f"run_id={run_id} status=failed error_type=DatasetError")
                run_store.fail_run(run_id, "DatasetError", f"Dataset '{dataset_id}' not found.", db)
                db.commit()
                return
                
            conv = conversation_store.get(conversation_id, db)
            if not conv:
                logger.error(f"run_id={run_id} status=failed error_type=ConversationError")
                run_store.fail_run(run_id, "ConversationError", f"Conversation '{conversation_id}' not found.", db)
                db.commit()
                return
                
            history = list(conv["messages"])
            if history and history[-1]["role"] == "user" and history[-1]["content"] == question:
                history = history[:-1]
                
            agent = DataScientistAgent(max_steps=10)
            
            result = agent.run(question, ctx, conversation_history=history)
            
            if result["status"] == "error":
                err_msg = result.get("errors", ["Unknown error"])[-1]
                err_type = "RateLimitError" if "rate_limit" in str(err_msg).lower() or "429" in str(err_msg) or "policy" in str(err_msg).lower() else "AgentExecutionError"
                logger.error(f"run_id={run_id} status=failed error_type={err_type}")
                run_store.fail_run(run_id, err_type, err_msg, db)
            else:
                duration = result.get("duration_sec", 0)
                logger.info(f"run_id={run_id} status=completed duration={duration} tools={result.get('tool_calls_count')} cache_hits={result.get('cache_hits')}")
                run_store.complete_run(run_id, result, db)
                
                answer = result.get("answer")
                if answer:
                    conversation_store.add_message(conversation_id, "assistant", answer, db)
            db.commit()
                    
        except Exception as e:
            db.rollback()
            logger.error(f"run_id={run_id} status=failed error_type=SystemError detail=\"{str(e)}\"")
            run_store.fail_run(run_id, "SystemError", str(e), db)
            db.commit()
