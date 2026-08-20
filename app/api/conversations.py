from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.services.conversation_store import conversation_store
from app.schemas.chat import ConversationResponse, ConversationMessage
from app.db.database import get_db

router = APIRouter(prefix="/api/v1/conversations", tags=["Conversations"])

@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = conversation_store.get(conversation_id, db)
    if not conv:
        raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found"})
        
    messages = [ConversationMessage(role=m["role"], content=m["content"]) for m in conv.get("messages", [])]
    
    return ConversationResponse(
        conversation_id=conv["conversation_id"],
        dataset_id=conv["dataset_id"],
        message_count=len(messages),
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
        messages=messages
    )

@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    success = conversation_store.delete(conversation_id, db)
    if not success:
        raise HTTPException(status_code=404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found"})
    db.commit()
    return {"status": "success", "message": "Conversation deleted"}
