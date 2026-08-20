from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Header, Request
import time
from typing import Optional
from sqlalchemy.orm import Session
import sqlalchemy

from app.services.dataset_store import dataset_store
from app.services.run_store import run_store
from app.services.conversation_store import conversation_store
from app.services.agent_runner import execute_agent_run
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.runs import RunStatus

from app.core.config import settings
from app.db.database import get_db

router = APIRouter(prefix="/api/v1/chat", tags=["Chat"])

# Simple in-memory rate limiter
chat_rate_limit_cache = {}

def check_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    current_time = time.time()
    
    if client_ip not in chat_rate_limit_cache:
        chat_rate_limit_cache[client_ip] = []
        
    # clean old requests
    chat_rate_limit_cache[client_ip] = [t for t in chat_rate_limit_cache[client_ip] if current_time - t < 60]
    
    if len(chat_rate_limit_cache[client_ip]) >= settings.CHAT_RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=429, 
            detail={"code": "TOO_MANY_REQUESTS", "message": "Rate limit exceeded. Try again later."}
        )
        
    chat_rate_limit_cache[client_ip].append(current_time)

@router.post(
    "", 
    response_model=ChatResponse,
    summary="Submit a chat message",
    description="Submits a message to the AI Data Scientist agent. Returns immediately with a run_id."
)
def chat_with_agent(
    request: ChatRequest, 
    background_tasks: BackgroundTasks, 
    req: Request,
    db: Session = Depends(get_db),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key")
):
    check_rate_limit(req)
    
    if idempotency_key:
        existing_run = run_store.get_run_by_idempotency_key(idempotency_key, db)
        if existing_run:
            # Note: We must ensure we don't accidentally return another user's run if they guess the key.
            # But we only have a global API key, so we just check dataset match
            if existing_run["dataset_id"] != request.dataset_id:
                raise HTTPException(status_code=400, detail={"code": "DATASET_MISMATCH", "message": "Idempotency key reused for different dataset."})
            
            return ChatResponse(
                run_id=existing_run["run_id"],
                conversation_id=existing_run["conversation_id"],
                dataset_id=existing_run["dataset_id"],
                status=existing_run["status"]
            )

    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail={"code": "BAD_REQUEST", "message": "Message cannot be empty."})
    
    if len(request.message) > settings.MAX_PROMPT_LENGTH:
        raise HTTPException(status_code=413, detail={"code": "PAYLOAD_TOO_LARGE", "message": f"Message exceeds maximum allowed length ({settings.MAX_PROMPT_LENGTH})."})
        
    if run_store.global_active_run_count(db) >= settings.MAX_ACTIVE_RUNS:
        raise HTTPException(status_code=429, detail={"code": "TOO_MANY_REQUESTS", "message": "Too many active runs across the system."})
        
    ctx = dataset_store.get(request.dataset_id, db)
    if not ctx:
        raise HTTPException(status_code=404, detail={"code": "DATASET_NOT_FOUND", "message": f"Dataset '{request.dataset_id}' was not found."})
        
    conversation_id = request.conversation_id
    
    try:
        if conversation_id:
            conv = conversation_store.get(conversation_id, db)
            if not conv:
                raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": f"Conversation '{conversation_id}' was not found."})
            if conv["dataset_id"] != request.dataset_id:
                raise HTTPException(status_code=400, detail={"code": "DATASET_MISMATCH", "message": "Conversation dataset_id does not match the requested dataset_id."})
            
            if run_store.has_active_run(conversation_id, db):
                raise HTTPException(status_code=409, detail={"code": "ACTIVE_RUN_EXISTS", "message": "Conversation already has an active run."})
        else:
            conversation_id = conversation_store.create(request.dataset_id, db)
            
        # Append the user message to the conversation immediately
        conversation_store.add_message(conversation_id, "user", request.message, db)
            
        # Create the run in queued state
        run_id = run_store.create_run(conversation_id, request.dataset_id, request.message, db, idempotency_key=idempotency_key)
        
        # Commit the transaction atomically
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except sqlalchemy.exc.IntegrityError as e:
        db.rollback()
        # Likely a race condition on the idempotency key or conversation
        if "idempotency_key" in str(e):
            raise HTTPException(
                status_code=409, 
                detail={"code": "CONFLICT", "message": "Concurrent request with same idempotency key."}
            )
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail={"code": "INTERNAL_ERROR", "message": str(e)})
    
    # Schedule execution
    background_tasks.add_task(execute_agent_run, run_id)
    
    return ChatResponse(
        run_id=run_id,
        conversation_id=conversation_id,
        dataset_id=request.dataset_id,
        status=RunStatus.QUEUED.value
    )
