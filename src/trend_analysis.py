# src/trend_analysis.py

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional

def sales_trend_analysis(
    df: pd.DataFrame,
    date_col: Optional[str] = None,
    value_col: Optional[str] = None,
    freq: str = "ME"
) -> Dict[str, Any]:
    
    # 1. Identify candidate columns
    datetime_cols = []
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            datetime_cols.append(col)
                
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    # Exclude potential identifiers from numeric columns
    numeric_metrics = [col for col in numeric_cols if df[col].nunique() < len(df) and not str(col).lower().endswith(('id', '_id'))]

    if not date_col:
        date_col = datetime_cols[0] if datetime_cols else None
    if not value_col:
        value_col = numeric_metrics[0] if numeric_metrics else (numeric_cols[0] if numeric_cols else None)
        
    if not date_col:
        return {
            "status": "error",
            "message": "Trend analysis unavailable: no suitable datetime column detected.",
            "candidates": {"datetime": datetime_cols, "numeric": numeric_metrics}
        }
        
    if not value_col:
        return {
            "status": "error",
            "message": "Trend analysis unavailable: no suitable numeric column detected.",
            "candidates": {"datetime": datetime_cols, "numeric": numeric_metrics}
        }
        
    if date_col not in df.columns or value_col not in df.columns:
         return {
             "status": "error",
             "message": f"Specified columns '{date_col}' or '{value_col}' not found."
         }

    results = {
        "status": "success",
        "date_column": date_col,
        "metric_column": value_col,
        "candidates": {"datetime": datetime_cols, "numeric": numeric_metrics}
    }

    # Prepare time series data
    ts_df = df[[date_col, value_col]].dropna().copy()
    if ts_df.empty:
         return {"status": "error", "message": "No valid data after dropping NA."}
         
    ts_df[date_col] = pd.to_datetime(ts_df[date_col], errors="coerce")
    ts_df = ts_df.dropna(subset=[date_col])
    
    if ts_df.empty:
         return {"status": "error", "message": "No valid datetime data."}

    ts_df = ts_df.set_index(date_col)
    
    # Check if we can resample based on the data span
    try:
        ts_df = ts_df.resample(freq).sum(numeric_only=True).reset_index()
    except Exception as e:
         return {"status": "error", "message": f"Resampling failed: {e}"}

    if ts_df.empty or len(ts_df) < 2:
         return {
             "status": "warning", 
             "message": "Not enough data points for trend analysis after resampling.",
             "time_series": ts_df.to_dict(orient="records") if not ts_df.empty else []
         }

    ts_df["growth_rate"] = ts_df[value_col].pct_change()
    ts_df["rolling_mean_3"] = ts_df[value_col].rolling(window=3, min_periods=1).mean()

    avg_growth = ts_df["growth_rate"].mean()

    if pd.isna(avg_growth):
        trend = "unknown"
        avg_growth = 0.0
    elif avg_growth > 0.02:
        trend = "increasing"
    elif avg_growth < -0.02:
        trend = "decreasing"
    else:
        trend = "stable"

    results["frequency"] = freq
    results["trend"] = trend
    results["average_growth_rate"] = round(float(avg_growth), 4)

    # Seasonality indicator (basic std of growth rate)
    results["growth_volatility"] = round(float(ts_df["growth_rate"].std()), 4) if not pd.isna(ts_df["growth_rate"].std()) else 0.0

    best_idx = ts_df["growth_rate"].idxmax()
    worst_idx = ts_df["growth_rate"].idxmin()
    
    if pd.notna(best_idx):
        # Convert timestamp to string for serialization
        best_row = ts_df.loc[best_idx].copy()
        best_row[date_col] = str(best_row[date_col])
        results["best_period"] = best_row.replace({np.nan: None}).to_dict()
    else:
        results["best_period"] = None
        
    if pd.notna(worst_idx):
        worst_row = ts_df.loc[worst_idx].copy()
        worst_row[date_col] = str(worst_row[date_col])
        results["worst_period"] = worst_row.replace({np.nan: None}).to_dict()
    else:
        results["worst_period"] = None

    ts_df[date_col] = ts_df[date_col].astype(str)
    ts_df = ts_df.replace({np.nan: None})
    results["time_series"] = ts_df.to_dict(orient="records")

    return results
