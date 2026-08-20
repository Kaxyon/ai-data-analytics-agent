from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request
from sqlalchemy.orm import Session
import pandas as pd
import io
import time

from app.services.dataset_store import dataset_store
from app.schemas.datasets import DatasetMetadataResponse, DatasetPreviewResponse
from src.core.context import AppContext
from src.tools.analytics_tools import profile_dataset
from app.core.config import settings
from app.db.database import get_db

router = APIRouter(prefix="/api/v1/datasets", tags=["Datasets"])

upload_rate_limit_cache = {}

def check_upload_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    current_time = time.time()
    
    if client_ip not in upload_rate_limit_cache:
        upload_rate_limit_cache[client_ip] = []
        
    upload_rate_limit_cache[client_ip] = [t for t in upload_rate_limit_cache[client_ip] if current_time - t < 60]
    
    if len(upload_rate_limit_cache[client_ip]) >= settings.UPLOAD_RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=429, 
            detail={"code": "TOO_MANY_REQUESTS", "message": "Rate limit exceeded. Try again later."}
        )
        
    upload_rate_limit_cache[client_ip].append(current_time)


@router.post(
    "", 
    response_model=DatasetMetadataResponse,
    summary="Upload a new dataset",
    description="Upload a CSV dataset. Parses and profiles the dataset automatically."
)
async def upload_dataset(
    req: Request,
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    check_upload_rate_limit(req)
    
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail={"code": "INVALID_CSV", "message": "Only CSV files are supported."})
    
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail={"code": "INVALID_CSV", "message": "File is empty."})
        
    if len(contents) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail={"code": "PAYLOAD_TOO_LARGE", "message": f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB}MB."})
        
    try:
        df = pd.read_csv(io.BytesIO(contents))
        if len(df) > settings.MAX_DATASET_ROWS:
            raise HTTPException(status_code=413, detail={"code": "DATASET_TOO_LARGE", "message": f"Dataset exceeds maximum allowed rows ({settings.MAX_DATASET_ROWS})."})
        if len(df.columns) > settings.MAX_DATASET_COLUMNS:
            raise HTTPException(status_code=413, detail={"code": "DATASET_TOO_LARGE", "message": f"Dataset exceeds maximum allowed columns ({settings.MAX_DATASET_COLUMNS})."})
            
        df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]
        
        ctx = AppContext(df)
        dataset_id = dataset_store.add(ctx, db, original_filename=file.filename)
        db.commit()
        
        profile = profile_dataset(ctx)
        if profile["status"] == "error":
            raise HTTPException(status_code=500, detail={"code": "INTERNAL_ERROR", "message": "Failed to profile dataset."})
            
        res = profile["result"]
        return DatasetMetadataResponse(
            dataset_id=dataset_id,
            filename=file.filename,
            rows=res["rows"],
            columns=res["columns"],
            column_names=res["column_names"],
            numeric_columns=res["numeric_columns"],
            categorical_columns=res["categorical_columns"],
            datetime_columns=res["datetime_columns"],
            missing_values=res["missing_values"]
        )
    except HTTPException:
        db.rollback()
        raise
    except pd.errors.EmptyDataError:
        db.rollback()
        raise HTTPException(status_code=400, detail={"code": "INVALID_CSV", "message": "CSV file is empty or malformed."})
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail={"code": "INVALID_DATASET", "message": f"Failed to load CSV: {str(e)}"})

@router.get("/{dataset_id}", response_model=DatasetMetadataResponse)
def get_dataset(dataset_id: str, db: Session = Depends(get_db)):
    ctx = dataset_store.get(dataset_id, db)
    if not ctx:
        raise HTTPException(status_code=404, detail={"code": "DATASET_NOT_FOUND", "message": f"Dataset '{dataset_id}' was not found."})
        
    profile = profile_dataset(ctx)
    res = profile["result"]
    return DatasetMetadataResponse(
        dataset_id=dataset_id,
        filename="unknown",
        rows=res["rows"],
        columns=res["columns"],
        column_names=res["column_names"],
        numeric_columns=res["numeric_columns"],
        categorical_columns=res["categorical_columns"],
        datetime_columns=res["datetime_columns"],
        missing_values=res["missing_values"]
    )

@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def preview_dataset(dataset_id: str, limit: int = 10, db: Session = Depends(get_db)):
    ctx = dataset_store.get(dataset_id, db)
    if not ctx:
        raise HTTPException(status_code=404, detail={"code": "DATASET_NOT_FOUND", "message": f"Dataset '{dataset_id}' was not found."})
        
    limit = min(limit, 20)
    limit = max(1, limit)
    
    sample = ctx.get_sample(limit)
    return DatasetPreviewResponse(
        dataset_id=dataset_id,
        rows_returned=len(sample),
        data=sample
    )
