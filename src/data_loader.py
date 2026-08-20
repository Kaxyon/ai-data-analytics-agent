# src/data_loader.py

import pandas as pd
from typing import Tuple, Dict, Any, Union
import io

def load_data(file_or_path: Union[str, io.IOBase]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Load CSV data, perform basic cleaning without dropping data,
    and return the dataframe along with metadata.
    """
    df = pd.read_csv(file_or_path)

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    # Detect duplicates
    duplicate_count = int(df.duplicated().sum())

    # Safely convert datetime columns
    datetime_cols = []
    for col in df.columns:
        if df[col].dtype == 'object':
            # Check if it looks like a date/time
            if any(kw in col for kw in ['date', 'time', 'timestamp', 'day', 'month', 'year']):
                try:
                    df[col] = pd.to_datetime(df[col], errors="coerce")
                except Exception:
                    pass
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            datetime_cols.append(col)

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    metadata = {
        "row_count": len(df),
        "column_count": len(df.columns),
        "column_names": df.columns.tolist(),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "datetime_columns": datetime_cols,
        "missing_values": df.isnull().sum().to_dict(),
        "duplicate_count": duplicate_count
    }

    return df, metadata
