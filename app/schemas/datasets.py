from pydantic import BaseModel
from typing import List, Dict, Any

class DatasetMetadataResponse(BaseModel):
    dataset_id: str
    filename: str = "unknown"
    rows: int
    columns: int
    column_names: List[str]
    numeric_columns: List[str]
    categorical_columns: List[str]
    datetime_columns: List[str]
    missing_values: Dict[str, int]

class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    rows_returned: int
    data: List[Dict[str, Any]]
