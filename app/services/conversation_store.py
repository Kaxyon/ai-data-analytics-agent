import uuid
import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import joinedload, Session
from app.db.database import SessionLocal
from app.db.models import Conversation, Message
from app.core.config import settings

class ConversationStore:
    def create(self, dataset_id: str, db: Session) -> str:
        conversation_id = f"conv_{uuid.uuid4().hex[:12]}"
        
        conv = Conversation(
            id=conversation_id,
            dataset_id=dataset_id,
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        db.add(conv)
        db.flush()
            
        return conversation_id

    def get(self, conversation_id: str, db: Session) -> Optional[Dict[str, Any]]:
        conv = db.query(Conversation).options(joinedload(Conversation.messages)).filter(Conversation.id == conversation_id).first()
        if not conv:
            return None
            
        return {
            "conversation_id": conv.id,
            "dataset_id": conv.dataset_id,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
            "messages": [{"role": m.role, "content": m.content} for m in conv.messages[-settings.MAX_CONVERSATION_MESSAGES:]]
        }

    def add_message(self, conversation_id: str, role: str, content: str, db: Session):
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conv:
            return
        
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=datetime.datetime.utcnow()
        )
        db.add(msg)
        conv.updated_at = datetime.datetime.utcnow()
        
        db.flush()

        # Enforce max messages constraint
        message_count = db.query(Message).filter(Message.conversation_id == conversation_id).count()
        if message_count > settings.MAX_CONVERSATION_MESSAGES:
            # Find messages to delete
            excess = message_count - settings.MAX_CONVERSATION_MESSAGES
            old_messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).limit(excess).all()
            for om in old_messages:
                db.delete(om)
            db.flush()

    def clear(self, conversation_id: str, db: Session):
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            db.query(Message).filter(Message.conversation_id == conversation_id).delete()
            conv.updated_at = datetime.datetime.utcnow()
            db.flush()

    def delete(self, conversation_id: str, db: Session) -> bool:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            db.delete(conv)
            db.flush()
            return True
        return False

conversation_store = ConversationStore()
