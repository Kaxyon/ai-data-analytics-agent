import os
import tempfile
import pandas as pd
from app.core.config import settings

class LocalStorage:
    def __init__(self):
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
    def _get_path(self, dataset_id: str) -> str:
        return os.path.join(settings.UPLOAD_DIR, f"{dataset_id}.csv")
        
    def save_dataset(self, dataset_id: str, df: pd.DataFrame) -> str:
        final_path = self._get_path(dataset_id)
        # atomic write using temporary file
        fd, temp_path = tempfile.mkstemp(dir=settings.UPLOAD_DIR, suffix=".tmp")
        os.close(fd)
        try:
            df.to_csv(temp_path, index=False)
            os.replace(temp_path, final_path)
            return final_path
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise e
            
    def get_dataset_path(self, dataset_id: str) -> str:
        return self._get_path(dataset_id)
        
    def delete_dataset(self, dataset_id: str) -> bool:
        path = self._get_path(dataset_id)
        if os.path.exists(path):
            try:
                os.remove(path)
                return True
            except OSError:
                return False
        return False
        
    def exists(self, dataset_id: str) -> bool:
        return os.path.exists(self._get_path(dataset_id))

storage = LocalStorage()
