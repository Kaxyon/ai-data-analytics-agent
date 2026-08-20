import os
import uuid
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.sql import text

from app.api import datasets, chat, runs, conversations
from app.api.auth import require_api_key
from app.db.database import engine, Base, SessionLocal
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if settings.ENVIRONMENT == "production":
        # Validate configuration is checked inside settings
        pass
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    yield
    # Shutdown
    engine.dispose()

app = FastAPI(
    title="AI Data Scientist API",
    description="Backend API for the autonomous AI Data Scientist.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
origins = []
if settings.CORS_ORIGINS:
    origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",")]

if origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Middleware for X-Request-ID
@app.middleware("http")
async def add_request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    request.state.request_id = request_id
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred."
                },
                "request_id": request_id
            },
            headers={"X-Request-ID": request_id}
        )

# Global Exception Handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = getattr(request.state, "request_id", None)
    
    # Try to map status codes to standard error codes
    code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        413: "PAYLOAD_TOO_LARGE",
        429: "TOO_MANY_REQUESTS",
        500: "INTERNAL_ERROR",
        503: "SERVICE_UNAVAILABLE"
    }
    
    # If detail is already our standard format, use it. Otherwise, wrap it.
    code = code_map.get(exc.status_code, "ERROR")
    
    # Very basic parsing if detail is a string
    message = exc.detail
    if isinstance(exc.detail, dict) and "code" in exc.detail:
        code = exc.detail["code"]
        message = exc.detail.get("message", "Error")
        
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": code,
                "message": message
            },
            "request_id": request_id
        }
    )

app.include_router(datasets.router, dependencies=[Depends(require_api_key)])
app.include_router(chat.router, dependencies=[Depends(require_api_key)])
app.include_router(runs.router, dependencies=[Depends(require_api_key)])
app.include_router(conversations.router, dependencies=[Depends(require_api_key)])

@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}

@app.get("/ready", tags=["Health"])
def readiness_check():
    try:
        # Check DB connection
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            
        # Check storage
        if not os.path.exists(settings.UPLOAD_DIR) or not os.access(settings.UPLOAD_DIR, os.W_OK):
            raise Exception("Upload directory is not writable")
            
        return {"status": "ready", "database": "ok", "storage": "ok"}
    except Exception as e:
        raise HTTPException(status_code=503, detail={"code": "SERVICE_NOT_READY", "message": "Service is not ready."})
