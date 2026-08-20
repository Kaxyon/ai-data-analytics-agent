from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class ChatRequest(BaseModel):
    dataset_id: str
    message: str = Field(..., max_length=2000)
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    run_id: str
    conversation_id: str
    dataset_id: str
    status: str

class ConversationMessage(BaseModel):
    role: str
    content: str

class ConversationResponse(BaseModel):
    conversation_id: str
    dataset_id: str
    message_count: int
    created_at: str
    updated_at: str
    messages: List[ConversationMessage]
