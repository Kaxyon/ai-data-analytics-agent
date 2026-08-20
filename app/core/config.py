import os
from pydantic_settings import BaseSettings
from pydantic import model_validator
import warnings

class Settings(BaseSettings):
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development") # development, testing, production
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/app.db")
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    
    # API Security
    API_KEY: str = os.getenv("API_KEY", "dev-api-key")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    
    # Upload Limits
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
    MAX_DATASET_ROWS: int = int(os.getenv("MAX_DATASET_ROWS", "100000"))
    MAX_DATASET_COLUMNS: int = int(os.getenv("MAX_DATASET_COLUMNS", "200"))
    
    # Run/Agent Limits
    MAX_PROMPT_LENGTH: int = int(os.getenv("MAX_PROMPT_LENGTH", "2000"))
    MAX_CONVERSATION_MESSAGES: int = int(os.getenv("MAX_CONVERSATION_MESSAGES", "20"))
    MAX_TOOL_RESULT_SIZE: int = int(os.getenv("MAX_TOOL_RESULT_SIZE", "12000"))
    MAX_ACTIVE_RUNS: int = int(os.getenv("MAX_ACTIVE_RUNS", "4"))
    
    # Storage
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./data/uploads")
    
    # Retention
    RUN_RETENTION_HOURS: int = int(os.getenv("RUN_RETENTION_HOURS", "24"))
    CONVERSATION_RETENTION_DAYS: int = int(os.getenv("CONVERSATION_RETENTION_DAYS", "7"))
    DATASET_RETENTION_DAYS: int = int(os.getenv("DATASET_RETENTION_DAYS", "30"))

    # Rate Limiting
    CHAT_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("CHAT_RATE_LIMIT_PER_MINUTE", "10"))
    UPLOAD_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("UPLOAD_RATE_LIMIT_PER_MINUTE", "5"))

    @model_validator(mode="after")
    def validate_production(self) -> 'Settings':
        if self.ENVIRONMENT not in ["development", "testing", "production"]:
            raise ValueError("ENVIRONMENT must be development, testing, or production")
            
        if self.ENVIRONMENT == "production":
            if self.API_KEY == "dev-api-key" or not self.API_KEY:
                raise ValueError("API_KEY must be explicitly configured in production")
            if self.DATABASE_URL == "sqlite:///./data/app.db" or not self.DATABASE_URL:
                raise ValueError("DATABASE_URL must be explicitly configured in production")
            if self.CORS_ORIGINS == "*":
                raise ValueError("CORS_ORIGINS cannot be '*' in production")
            self.DEBUG = False
        return self

settings = Settings()
