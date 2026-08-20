import pandas as pd
from typing import Dict, Any, Optional

from src.core.context import AppContext
from src.query.query_engine import execute_query
from src.tools.analytics_tools import _format_success, _format_error

def _run_engine(tool_name: str, context: AppContext, query_spec: Dict[str, Any]) -> Dict[str, Any]:
    if not context.has_dataset():
        return _format_error(tool_name, "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        result = execute_query(context.get_dataframe(), query_spec)
        return _format_success(tool_name, result)
    except ValueError as e:
        return _format_error(tool_name, str(e), "ValidationError")
    except Exception as e:
        return _format_error(tool_name, str(e), type(e).__name__)

def filter_data(context: AppContext, filters: list) -> Dict[str, Any]:
    spec = {"operation": "filter", "filters": filters}
    return _run_engine("filter_data", context, spec)

def aggregate_data(context: AppContext, metric: str = None, aggregation: str = "count", group_by: Any = None) -> Dict[str, Any]:
    spec = {"operation": "groupby"}
    if group_by:
        spec["group_by"] = group_by if isinstance(group_by, list) else [group_by]
    if metric:
        spec["metric"] = metric
    spec["aggregation"] = aggregation
    return _run_engine("aggregate_data", context, spec)

def rank_data(context: AppContext, group_by: Any, metric: str, aggregation: str = "sum", n: int = 5, ascending: bool = False) -> Dict[str, Any]:
    spec = {
        "operation": "top_n",
        "group_by": group_by if isinstance(group_by, list) else [group_by],
        "metric": metric,
        "aggregation": aggregation,
        "n": n,
        "ascending": ascending
    }
    return _run_engine("rank_data", context, spec)

def value_counts(context: AppContext, column: str, n: int = 10) -> Dict[str, Any]:
    spec = {"operation": "value_counts", "column": column, "top_n": n}
    return _run_engine("value_counts", context, spec)

def correlation(context: AppContext, columns: list = None) -> Dict[str, Any]:
    spec = {"operation": "correlation"}
    if columns:
        spec["columns"] = columns
    return _run_engine("correlation", context, spec)

# Internal deterministic API preserved
def query_data(context: AppContext, query_spec: Dict[str, Any]) -> Dict[str, Any]:
    return _run_engine("query_data", context, query_spec)
