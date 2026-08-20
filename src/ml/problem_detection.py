import pandas as pd
import numpy as np

def suggest_targets(df: pd.DataFrame) -> list:
    """Suggest potential target columns for ML based on cardinality and nulls."""
    targets = []
    
    for col in df.columns:
        if df[col].isnull().mean() > 0.5:
            continue
            
        unique_vals = df[col].nunique()
        dtype = df[col].dtype
        
        # Binary classification
        if unique_vals == 2:
            targets.append({
                "column": col,
                "problem_type": "binary_classification",
                "reason": "exactly 2 unique values"
            })
        # Multiclass classification
        elif (pd.api.types.is_object_dtype(dtype) or isinstance(dtype, pd.CategoricalDtype) or pd.api.types.is_string_dtype(dtype)) and 2 < unique_vals < 20:
            targets.append({
                "column": col,
                "problem_type": "multiclass_classification",
                "reason": f"categorical with {unique_vals} unique values"
            })
        # Regression
        elif pd.api.types.is_numeric_dtype(dtype):
            is_float = pd.api.types.is_float_dtype(dtype)
            if unique_vals > 20 and (is_float or unique_vals < len(df)) and not str(col).lower().endswith(('id', '_id')):
                targets.append({
                    "column": col,
                    "problem_type": "regression",
                    "reason": "numeric continuous values"
                })
                
    return targets

def detect_problem_type(df: pd.DataFrame, target_column: str) -> dict:
    if target_column not in df.columns:
        return {"problem_type": "unsupported", "reason": "Target column not found"}
        
    dtype = df[target_column].dtype
    unique_vals = df[target_column].dropna().nunique()
    
    if unique_vals == 2:
        return {"problem_type": "binary_classification", "reason": "Target has exactly 2 unique values"}
    
    if pd.api.types.is_numeric_dtype(dtype):
        if pd.api.types.is_float_dtype(dtype) or unique_vals > 20:
            return {"problem_type": "regression", "reason": "Target is numeric and continuous"}
        else:
            return {"problem_type": "multiclass_classification", "reason": "Target is numeric but low cardinality"}
            
    if pd.api.types.is_object_dtype(dtype) or isinstance(dtype, pd.CategoricalDtype) or pd.api.types.is_string_dtype(dtype):
        if unique_vals <= 100:
            return {"problem_type": "multiclass_classification", "reason": "Target is categorical"}
        else:
            return {"problem_type": "unsupported", "reason": "Categorical target has too many unique values (>100)"}

    return {"problem_type": "unsupported", "reason": "Unrecognized data type"}
