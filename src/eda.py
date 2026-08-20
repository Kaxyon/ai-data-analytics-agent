# src/eda.py

import pandas as pd
import numpy as np
from typing import Dict, Any

def basic_eda(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Perform generic exploratory data analysis on an arbitrary dataset.
    """
    eda_results = {}

    # Dataset-level information
    eda_results["dataset"] = {
        "rows": len(df),
        "columns": len(df.columns),
        "memory_usage_bytes": int(df.memory_usage(deep=True).sum()),
        "duplicate_count": int(df.duplicated().sum()),
        "missing_values": df.isnull().sum().to_dict()
    }

    # Numeric analysis
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    numeric_summary = {}
    for col in numeric_cols:
        col_data = df[col].dropna()
        if not col_data.empty:
            numeric_summary[col] = {
                "count": int(col_data.count()),
                "mean": float(col_data.mean()),
                "median": float(col_data.median()),
                "std": float(col_data.std()) if len(col_data) > 1 else 0.0,
                "min": float(col_data.min()),
                "max": float(col_data.max()),
                "q25": float(col_data.quantile(0.25)),
                "q75": float(col_data.quantile(0.75))
            }
    eda_results["numeric_summary"] = numeric_summary

    # Categorical analysis
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    cat_summary = {}
    for col in categorical_cols:
        col_data = df[col].dropna()
        if not col_data.empty:
            cat_summary[col] = {
                "unique_values": int(col_data.nunique()),
                "most_frequent": str(col_data.mode().iloc[0]) if not col_data.mode().empty else None,
                "top_5_distribution": col_data.value_counts().head(5).to_dict()
            }
    eda_results["categorical_summary"] = cat_summary

    # Data-quality information
    data_quality = {
        "high_missingness": [],
        "constant_columns": [],
        "high_cardinality": [],
        "potential_identifiers": []
    }
    
    total_rows = len(df)
    if total_rows > 0:
        for col in df.columns:
            missing_pct = df[col].isnull().sum() / total_rows
            if missing_pct > 0.5:
                data_quality["high_missingness"].append(col)
            
            unique_count = df[col].nunique()
            if unique_count == 1:
                data_quality["constant_columns"].append(col)
            
            if col in categorical_cols and unique_count > 100:
                data_quality["high_cardinality"].append(col)
                
            if unique_count == total_rows and total_rows > 1:
                data_quality["potential_identifiers"].append(col)
                
    eda_results["data_quality"] = data_quality

    return eda_results
