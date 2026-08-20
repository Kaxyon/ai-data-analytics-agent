import os
import datetime
from app.db import database
from app.db.models import Run, Conversation, Dataset
from app.core.config import settings
from app.core.logger import logger

def cleanup_stale_runs():
    """Fail runs that have been stuck in RUNNING state for too long."""
    with database.SessionLocal() as db:
        pass

def run_cleanup():
    """Removes expired datasets, conversations, and runs."""
    now = datetime.datetime.utcnow()
    run_cutoff = now - datetime.timedelta(hours=settings.RUN_RETENTION_HOURS)
    conv_cutoff = now - datetime.timedelta(days=settings.CONVERSATION_RETENTION_DAYS)
    ds_cutoff = now - datetime.timedelta(days=settings.DATASET_RETENTION_DAYS)
    
    with database.SessionLocal() as db:
        # Cleanup old runs (only if they are not active)
        old_runs = db.query(Run).filter(Run.created_at < run_cutoff, Run.status.in_(["completed", "failed"])).all()
        for r in old_runs:
            db.delete(r)
        
        # Cleanup old conversations
        old_convs = db.query(Conversation).filter(Conversation.updated_at < conv_cutoff).all()
        for c in old_convs:
            db.delete(c)
            
        # Cleanup old datasets
        old_datasets = db.query(Dataset).filter(Dataset.created_at < ds_cutoff).all()
        for ds in old_datasets:
            if os.path.exists(ds.file_path):
                try:
                    os.remove(ds.file_path)
                except OSError as e:
                    logger.error(f"Failed to remove file {ds.file_path}: {e}")
            db.delete(ds)
            
        db.commit()
        
        logger.info(f"Cleanup completed. Deleted {len(old_runs)} runs, {len(old_convs)} conversations, {len(old_datasets)} datasets.")
        return {
            "runs_deleted": len(old_runs),
            "conversations_deleted": len(old_convs),
            "datasets_deleted": len(old_datasets)
        }
