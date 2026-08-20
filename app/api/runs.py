from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.services.run_store import run_store
from app.schemas.runs import RunResponse
from app.db.database import get_db

router = APIRouter(prefix="/api/v1/runs", tags=["Runs"])

@router.get("/{run_id}", response_model=RunResponse)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run_data = run_store.get_run(run_id, db)
    if not run_data:
        raise HTTPException(status_code=404, detail={"code": "RUN_NOT_FOUND", "message": f"Run '{run_id}' was not found."})
    return RunResponse(**run_data)
