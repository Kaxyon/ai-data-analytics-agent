import os
import pandas as pd
from typing import Optional
from src.core.context import AppContext
from app.core.config import settings
from app.db.database import SessionLocal
from app.db.models import Dataset
from sqlalchemy.orm import Session
from app.services.storage import storage

class DatasetStore:
    def __init__(self):
        self._cache = {}
        
    def _get_session(self, db: Optional[Session] = None):
        if db is not None:
            yield db
        else:
            with SessionLocal() as session:
                yield session

    def add(self, context: AppContext, db: Optional[Session] = None, original_filename: str = "unknown.csv") -> str:
        dataset_id = context.dataset_id
        if not dataset_id:
            raise ValueError("Context missing dataset_id")
            
        df = context.get_dataframe()
        if df is not None:
            file_path = storage.save_dataset(dataset_id, df)
        else:
            file_path = storage.get_dataset_path(dataset_id)
        
        db_session = next(self._get_session(db))
        
        db_dataset = db_session.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not db_dataset:
            db_dataset = Dataset(
                id=dataset_id,
                original_filename=original_filename,
                file_path=file_path,
                row_count=len(df) if df is not None else 0,
                column_count=len(df.columns) if df is not None else 0
            )
            db_session.add(db_dataset)
            try:
                if db is None:
                    db_session.commit()
                else:
                    db_session.flush()
            except Exception as e:
                storage.delete_dataset(dataset_id)
                if db is None:
                    db_session.rollback()
                raise e
                
        self._cache[dataset_id] = context
        return dataset_id

    def get(self, dataset_id: str, db: Optional[Session] = None) -> Optional[AppContext]:
        if dataset_id in self._cache:
            return self._cache[dataset_id]
            
        db_session = next(self._get_session(db))
        db_dataset = db_session.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not db_dataset:
            return None
            
        if not storage.exists(dataset_id):
            return None
            
        df = pd.read_csv(storage.get_dataset_path(dataset_id))
        ctx = AppContext(df)
        ctx.dataset_id = dataset_id 
        self._cache[dataset_id] = ctx
        return ctx

    def delete(self, dataset_id: str, db: Optional[Session] = None) -> bool:
        if dataset_id in self._cache:
            del self._cache[dataset_id]
            
        db_session = next(self._get_session(db))
        db_dataset = db_session.query(Dataset).filter(Dataset.id == dataset_id).first()
        if db_dataset:
            storage.delete_dataset(dataset_id)
            db_session.delete(db_dataset)
            if db is None:
                db_session.commit()
            else:
                db_session.flush()
            return True
        return False

    def exists(self, dataset_id: str, db: Optional[Session] = None) -> bool:
        db_session = next(self._get_session(db))
        return db_session.query(Dataset).filter(Dataset.id == dataset_id).first() is not None

dataset_store = DatasetStore()
