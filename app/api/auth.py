from fastapi import Security, HTTPException, status
from fastapi.security.api_key import APIKeyHeader
from app.core.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def require_api_key(api_key_header: str = Security(api_key_header)):
    if not settings.API_KEY and settings.ENVIRONMENT != "production":
        # Development fallback when no API key is configured
        return True
        
    if api_key_header == settings.API_KEY:
        return True
        
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_API_KEY", "message": "Invalid or missing API key"}
    )
