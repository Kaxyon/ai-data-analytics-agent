import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Union

ALLOWED_OPERATORS = ["==", "!=", ">", ">=", "<", "<=", "in", "not_in", "contains", "between"]
ALLOWED_AGGREGATIONS = ["count", "sum", "mean", "median", "min", "max", "std"]
MAX_ROWS_RETURNED = 20

def _safe_convert_value(val: Any) -> Any:
    """Ensure JSON serializability."""
    if pd.isna(val):
        return None
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        return float(val)
    if isinstance(val, (np.bool_, bool)):
        return bool(val)
    if isinstance(val, pd.Timestamp) or type(val).__name__ == 'datetime64':
        return str(val)
    return str(val)

def _df_to_records(df: pd.DataFrame, limit: int = MAX_ROWS_RETURNED) -> List[Dict[str, Any]]:
    records = []
    for _, row in df.head(limit).iterrows():
        records.append({str(k): _safe_convert_value(v) for k, v in row.to_dict().items()})
    return records

def _validate_columns(df: pd.DataFrame, columns: List[str]) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"Columns not found: {missing}")

def execute_query(df: pd.DataFrame, query_spec: Dict[str, Any]) -> Dict[str, Any]:
    operation = query_spec.get("operation")
    if not operation:
        raise ValueError("Missing 'operation' in query spec.")

    result_payload = {
        "operation": operation,
        "rows_analyzed": len(df)
    }

    if operation == "describe":
        columns = query_spec.get("columns", df.columns.tolist())
        _validate_columns(df, columns)
        desc_df = df[columns].describe(include='all').T
        desc_df.index.name = "column"
        desc_df = desc_df.reset_index()
        result_payload["result"] = _df_to_records(desc_df, limit=100)
        return result_payload

    elif operation == "value_counts":
        column = query_spec.get("column")
        top_n = query_spec.get("top_n", 10)
        if not column:
            raise ValueError("Missing 'column' for value_counts")
        _validate_columns(df, [column])
        
        counts = df[column].value_counts().head(top_n)
        result_payload["result"] = [
            {"value": _safe_convert_value(k), "count": int(v)} 
            for k, v in counts.items()
        ]
        return result_payload

    elif operation == "correlation":
        columns = query_spec.get("columns")
        if columns:
            _validate_columns(df, columns)
            target_df = df[columns]
        else:
            target_df = df
            
        numeric_df = target_df.select_dtypes(include=[np.number])
        if numeric_df.empty:
            raise ValueError("No numeric columns available for correlation.")
            
        corr_matrix = numeric_df.corr().round(4)
        
        pairs = []
        cols = corr_matrix.columns
        for i in range(len(cols)):
            for j in range(i+1, len(cols)):
                c1, c2 = cols[i], cols[j]
                val = corr_matrix.iloc[i, j]
                if not pd.isna(val):
                    pairs.append({"var1": str(c1), "var2": str(c2), "correlation": float(val)})
                    
        pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)
        result_payload["result"] = {
            "top_correlations": pairs[:15]
        }
        return result_payload

    elif operation in ["filter", "groupby", "sort", "top_n"]:
        current_df = df.copy()
        
        # 1. Apply Filters
        filters = query_spec.get("filters", [])
        logical_mode = query_spec.get("logical_mode", "AND").upper()
        
        if filters:
            masks = []
            for f in filters:
                col = f.get("column")
                op = f.get("operator")
                val = f.get("value")
                
                if not col or not op:
                    raise ValueError(f"Filter missing 'column' or 'operator': {f}")
                _validate_columns(current_df, [col])
                if op not in ALLOWED_OPERATORS:
                    raise ValueError(f"Unsupported operator '{op}'. Allowed: {ALLOWED_OPERATORS}")
                    
                series = current_df[col]
                if op == "==":
                    mask = series == val
                elif op == "!=":
                    mask = series != val
                elif op == ">":
                    mask = series > val
                elif op == ">=":
                    mask = series >= val
                elif op == "<":
                    mask = series < val
                elif op == "<=":
                    mask = series <= val
                elif op == "in":
                    if not isinstance(val, list):
                        raise ValueError("'in' operator requires a list value.")
                    mask = series.isin(val)
                elif op == "not_in":
                    if not isinstance(val, list):
                        raise ValueError("'not_in' operator requires a list value.")
                    mask = ~series.isin(val)
                elif op == "contains":
                    mask = series.astype(str).str.contains(str(val), case=False, na=False)
                elif op == "between":
                    if not isinstance(val, list) or len(val) != 2:
                        raise ValueError("'between' operator requires a list of 2 values.")
                    mask = series.between(val[0], val[1])
                else:
                    raise ValueError(f"Operator {op} not implemented.")
                    
                masks.append(mask)
                
            if masks:
                if logical_mode == "OR":
                    combined_mask = masks[0]
                    for m in masks[1:]:
                        combined_mask = combined_mask | m
                else:
                    combined_mask = masks[0]
                    for m in masks[1:]:
                        combined_mask = combined_mask & m
                current_df = current_df[combined_mask]
                
            result_payload["rows_after_filter"] = len(current_df)
        
        # 2. Apply Groupby
        group_cols = query_spec.get("group_by", [])
        if isinstance(group_cols, str):
            group_cols = [group_cols]
            
        if group_cols:
            _validate_columns(current_df, group_cols)
            metric_col = query_spec.get("metric")
            agg_func = query_spec.get("aggregation", "count")
            
            if agg_func not in ALLOWED_AGGREGATIONS:
                raise ValueError(f"Unsupported aggregation '{agg_func}'. Allowed: {ALLOWED_AGGREGATIONS}")
                
            if metric_col:
                _validate_columns(current_df, [metric_col])
                if agg_func != "count" and not pd.api.types.is_numeric_dtype(current_df[metric_col]):
                    raise ValueError(f"Aggregation '{agg_func}' requires numeric metric column. '{metric_col}' is not numeric.")
                    
                grouped = current_df.groupby(group_cols)[metric_col].agg(agg_func).reset_index()
                grouped.rename(columns={metric_col: f"{metric_col}_{agg_func}"}, inplace=True)
                sort_col = f"{metric_col}_{agg_func}"
            else:
                if agg_func != "count":
                    raise ValueError(f"Aggregation '{agg_func}' requires a 'metric' column.")
                grouped = current_df.groupby(group_cols).size().reset_index(name="count")
                sort_col = "count"
                
            current_df = grouped
            result_payload["total_groups"] = len(current_df)
        elif operation == "groupby" or operation == "top_n":
            metric_col = query_spec.get("metric")
            agg_func = query_spec.get("aggregation", "count")
            
            if agg_func not in ALLOWED_AGGREGATIONS:
                raise ValueError(f"Unsupported aggregation '{agg_func}'. Allowed: {ALLOWED_AGGREGATIONS}")
                
            if metric_col:
                _validate_columns(current_df, [metric_col])
                if agg_func != "count" and not pd.api.types.is_numeric_dtype(current_df[metric_col]):
                    raise ValueError(f"Aggregation '{agg_func}' requires numeric metric column. '{metric_col}' is not numeric.")
                    
                val = current_df[metric_col].agg(agg_func)
                current_df = pd.DataFrame({f"{metric_col}_{agg_func}": [val]})
            else:
                if agg_func != "count":
                    raise ValueError(f"Aggregation '{agg_func}' requires a 'metric' column.")
                current_df = pd.DataFrame({"count": [len(current_df)]})
        
        # 3. Apply Sort
        sort_by = query_spec.get("sort_by")
        ascending = query_spec.get("ascending", False)
        
        if sort_by:
            if isinstance(sort_by, str):
                sort_by = [sort_by]
            _validate_columns(current_df, sort_by)
            current_df = current_df.sort_values(by=sort_by, ascending=ascending)
        elif group_cols:
            current_df = current_df.sort_values(by=sort_col, ascending=ascending)
            
        # 4. Limit results (Top N or default max rows)
        n = query_spec.get("n", MAX_ROWS_RETURNED)
        if not isinstance(n, int) or n <= 0:
            raise ValueError("'n' must be a positive integer.")
            
        n = min(n, MAX_ROWS_RETURNED)
        
        result_payload["result"] = _df_to_records(current_df, limit=n)
        return result_payload
        
    else:
        raise ValueError(f"Unsupported operation '{operation}'")
