from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON, Boolean, Index
from sqlalchemy.orm import relationship
import datetime
import uuid

from app.db.database import Base

def generate_uuid() -> str:
    return uuid.uuid4().hex

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String, primary_key=True, index=True)
    original_filename = Column(String)
    file_path = Column(String)
    row_count = Column(Integer)
    column_count = Column(Integer)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, index=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, index=True)

    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    conversation_id = Column(String, ForeignKey("conversations.id"), index=True)
    role = Column(String)
    content = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    conversation = relationship("Conversation", back_populates="messages")

class Run(Base):
    __tablename__ = "runs"

    id = Column(String, primary_key=True, index=True)
    idempotency_key = Column(String, unique=True, index=True, nullable=True)
    dataset_id = Column(String, ForeignKey("datasets.id"), index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), index=True)
    status = Column(String, index=True)
    question = Column(String)
    answer = Column(String, nullable=True)
    error_json = Column(JSON, nullable=True)
    start_time = Column(DateTime, default=datetime.datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    duration_sec = Column(Float, nullable=True)
    termination_reason = Column(String, nullable=True)
    
    steps = Column(Integer, default=0)
    llm_calls = Column(Integer, default=0)
    successful_tool_calls = Column(Integer, default=0)
    failed_tool_calls = Column(Integer, default=0)
    cache_hits = Column(Integer, default=0)
    cache_misses = Column(Integer, default=0)
    total_llm_duration_sec = Column(Float, nullable=True)
    total_tool_duration_sec = Column(Float, nullable=True)
    
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    tool_calls = relationship("ToolCall", back_populates="run", cascade="all, delete-orphan", order_by="ToolCall.created_at")

class ToolCall(Base):
    __tablename__ = "tool_calls"

    id = Column(String, primary_key=True, default=generate_uuid)
    run_id = Column(String, ForeignKey("runs.id"), index=True)
    step = Column(Integer)
    tool_name = Column(String)
    arguments_json = Column(JSON)
    status = Column(String)
    result_json = Column(JSON, nullable=True)
    duration_sec = Column(Float, nullable=True)
    cache_hit = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)

    run = relationship("Run", back_populates="tool_calls")
