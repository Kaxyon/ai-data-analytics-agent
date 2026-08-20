import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List

from src.eda import basic_eda
from src.trend_analysis import sales_trend_analysis
from src.anomaly_detection import anomaly_summary
from src.core.context import AppContext

def _format_success(tool_name: str, result: Any) -> Dict[str, Any]:
    return {
        "status": "success",
        "tool": tool_name,
        "result": result,
        "error": None
    }

def _format_error(tool_name: str, message: str, error_type: str = "ExecutionError") -> Dict[str, Any]:
    return {
        "status": "error",
        "tool": tool_name,
        "result": None,
        "error": {
            "type": error_type,
            "message": message
        }
    }

def profile_dataset(context: AppContext) -> Dict[str, Any]:
    """
    Profile the dataset and return structured metadata.
    """
    if not context.has_dataset():
        return _format_error("profile_dataset", "No dataset is currently loaded.", "DatasetNotLoaded")
    df = context.get_dataframe()
    try:
        duplicate_count = int(df.duplicated().sum())
        
        datetime_cols = []
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                datetime_cols.append(str(col))
                
        numeric_cols = [str(c) for c in df.select_dtypes(include=["number"]).columns.tolist()]
        categorical_cols = [str(c) for c in df.select_dtypes(include=["object", "category"]).columns.tolist()]
        
        potential_ids = [str(col) for col in df.columns if df[col].nunique() == len(df) and len(df) > 1]
        missing = {str(k): int(v) for k, v in df.isnull().sum().items()}

        result = {
            "dataset_id": context.dataset_id,
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": [str(c) for c in df.columns],
            "data_types": {str(col): str(dtype) for col, dtype in df.dtypes.items()},
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "datetime_columns": datetime_cols,
            "missing_values": missing,
            "duplicate_count": duplicate_count,
            "potential_identifier_columns": potential_ids
        }
        return _format_success("profile_dataset", result)
    except Exception as e:
        return _format_error("profile_dataset", str(e), type(e).__name__)

def run_eda(context: AppContext) -> Dict[str, Any]:
    """
    Run exploratory data analysis on the dataset.
    """
    if not context.has_dataset():
        return _format_error("run_eda", "No dataset is currently loaded.", "DatasetNotLoaded")
    df = context.get_dataframe()
    try:
        result = basic_eda(df)
        return _format_success("run_eda", result)
    except Exception as e:
        return _format_error("run_eda", str(e), type(e).__name__)

def analyze_trends(
    context: AppContext, 
    date_column: Optional[str] = None, 
    metric_column: Optional[str] = None, 
    frequency: str = "ME"
) -> Dict[str, Any]:
    """
    Run trend analysis on a time series.
    """
    if not context.has_dataset():
        return _format_error("analyze_trends", "No dataset is currently loaded.", "DatasetNotLoaded")
    df = context.get_dataframe()
    try:
        if date_column is None or metric_column is None:
            datetime_cols = [str(c) for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
            numeric_cols = [str(c) for c in df.select_dtypes(include=[np.number]).columns.tolist()]
            numeric_metrics = [c for c in numeric_cols if df[c].nunique() < len(df) and not c.lower().endswith(('id', '_id'))]
            
            return _format_success("analyze_trends", {
                "message": "Please specify 'date_column' and 'metric_column' from the candidates.",
                "candidates": {
                    "datetime_columns": datetime_cols,
                    "numeric_columns": numeric_metrics
                }
            })

        result = sales_trend_analysis(df, date_col=date_column, value_col=metric_column, freq=frequency)
        if result.get("status") == "error":
            return _format_error("analyze_trends", result.get("message", "Unknown error"), "AnalysisError")
        return _format_success("analyze_trends", result)
    except Exception as e:
        return _format_error("analyze_trends", str(e), type(e).__name__)

def detect_anomalies(
    context: AppContext,
    method: str = "isolation_forest",
    columns: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Detect anomalies in the dataset.
    """
    if not context.has_dataset():
        return _format_error("detect_anomalies", "No dataset is currently loaded.", "DatasetNotLoaded")
    df = context.get_dataframe()
    try:
        if columns is None or len(columns) == 0:
            numeric_cols = [str(c) for c in df.select_dtypes(include=[np.number]).columns.tolist()]
            candidate_features = [c for c in numeric_cols if not c.lower().endswith(('id', '_id'))]
            return _format_success("detect_anomalies", {
                "message": "Please specify 'columns' for anomaly detection.",
                "candidates": candidate_features
            })

        result = anomaly_summary(df, features=columns, method=method)
        if result.get("status") == "error":
            return _format_error("detect_anomalies", result.get("message", "Unknown error"), "AnalysisError")
        return _format_success("detect_anomalies", result)
    except Exception as e:
        return _format_error("detect_anomalies", str(e), type(e).__name__)
