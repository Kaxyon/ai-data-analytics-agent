import pandas as pd
import numpy as np
import pytest

from src.core.context import AppContext
from src.tools.analytics_tools import profile_dataset, run_eda, detect_anomalies
from src.tools.ml_tools import compare_models

@pytest.fixture
def df():
    return pd.DataFrame({
        "num_col": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        "cat_col": ["A", "B", "A", "B", "A", "B", "A", "B", "A", "B", "A", "B"],
        "target": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
    })

def test_context_creation(df):
    ctx = AppContext(df)
    assert ctx.has_dataset()
    assert ctx.dataset_id is not None
    assert len(ctx.dataset_id) > 0
    assert ctx.get_row_count() == 12

def test_safe_inspection(df):
    ctx = AppContext(df)
    schema = ctx.get_schema()
    assert "num_col" in schema
    assert "target" in schema

    # Sample should be bounded
    sample = ctx.get_sample(n=100) # request more than exists
    assert len(sample) <= 10 # get_sample internally caps at 10

    col_info = ctx.get_column_info("num_col")
    assert "error" not in col_info
    assert col_info["min"] == 1
    assert col_info["max"] == 12

    cat_info = ctx.get_column_info("cat_col")
    assert "mode" in cat_info

def test_error_handling():
    ctx = AppContext() # No dataset
    assert not ctx.has_dataset()
    assert ctx.get_row_count() == 0
    assert ctx.get_column_names() == []
    
    schema = ctx.get_schema()
    assert schema == {}

    sample = ctx.get_sample(5)
    assert sample == []

    col_info = ctx.get_column_info("missing")
    assert "error" in col_info

    # Invalid column on real dataset
    ctx2 = AppContext(pd.DataFrame({"a": [1]}))
    assert "error" in ctx2.get_column_info("b")

def test_tool_integration(df):
    ctx = AppContext(df)
    
    # Analytics tools
    prof = profile_dataset(ctx)
    assert prof["status"] == "success"
    
    eda = run_eda(ctx)
    assert eda["status"] == "success"
    
    anom = detect_anomalies(ctx)
    assert anom["status"] == "success"
    
    # ML tools
    comp = compare_models(ctx, "target")
    assert comp["status"] == "success"

def test_tool_error_handling():
    ctx = AppContext() # No dataset
    
    prof = profile_dataset(ctx)
    assert prof["status"] == "error"
    assert prof["error"]["type"] == "DatasetNotLoaded"
    
    comp = compare_models(ctx, "target")
    assert comp["status"] == "error"
    assert comp["error"]["type"] == "DatasetNotLoaded"
