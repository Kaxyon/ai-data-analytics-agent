import pandas as pd
import hashlib
from typing import Dict, Any, Optional, List

class AppContext:
    def __init__(self, df: Optional[pd.DataFrame] = None, metadata: Optional[Dict[str, Any]] = None):
        self._df = df
        self.metadata = metadata or {}
        self.dataset_id = self._generate_id(df) if df is not None else None
        
        # Future state fields
        self.selected_target: Optional[str] = None
        self.detected_problem_type: Optional[str] = None
        self.selected_model: Optional[str] = None
        self.latest_analysis_results: Dict[str, Any] = {}
        self.latest_model_results: Dict[str, Any] = {}

    def _generate_id(self, df: pd.DataFrame) -> str:
        """Generate a deterministic ID based on column names and shape."""
        if df is None or df.empty:
            return "empty"
        cols_str = "".join(str(c) for c in df.columns)
        shape_str = f"{df.shape[0]}x{df.shape[1]}"
        raw_str = f"{cols_str}_{shape_str}"
        return hashlib.md5(raw_str.encode('utf-8')).hexdigest()[:8]

    def has_dataset(self) -> bool:
        return self._df is not None

    def get_dataframe(self) -> Optional[pd.DataFrame]:
        return self._df

    def get_row_count(self) -> int:
        return len(self._df) if self.has_dataset() else 0

    def get_column_names(self) -> List[str]:
        return list(self._df.columns) if self.has_dataset() else []

    def get_schema(self) -> Dict[str, str]:
        if not self.has_dataset():
            return {}
        return {str(col): str(dtype) for col, dtype in self._df.dtypes.items()}

    def get_sample(self, n: int = 5) -> List[Dict[str, Any]]:
        if not self.has_dataset():
            return []
        n_sample = min(n, 10, len(self._df))
        sample_df = self._df.head(n_sample).copy()
        
        for col in sample_df.columns:
            if pd.api.types.is_datetime64_any_dtype(sample_df[col]):
                sample_df[col] = sample_df[col].astype(str)
                
        sample_df = sample_df.replace({float('nan'): None})
        return sample_df.to_dict(orient="records")

    def get_column_info(self, column: str) -> Dict[str, Any]:
        if not self.has_dataset():
            return {"error": "No dataset loaded."}
        if column not in self._df.columns:
            return {"error": f"Column '{column}' not found."}
            
        col_data = self._df[column]
        info = {
            "name": column,
            "dtype": str(col_data.dtype),
            "missing_count": int(col_data.isnull().sum()),
            "unique_count": int(col_data.nunique())
        }
        
        if pd.api.types.is_numeric_dtype(col_data):
            if not col_data.dropna().empty:
                info["min"] = float(col_data.min())
                info["max"] = float(col_data.max())
                info["mean"] = float(col_data.mean())
            else:
                info["min"] = None
                info["max"] = None
                info["mean"] = None
        else:
            info["mode"] = str(col_data.mode().iloc[0]) if not col_data.mode().empty else None
            
        return info
