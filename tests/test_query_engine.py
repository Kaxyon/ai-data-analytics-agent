import pytest
import pandas as pd
import numpy as np

from src.query.query_engine import execute_query, MAX_ROWS_RETURNED

@pytest.fixture
def df():
    return pd.DataFrame({
        "country": ["Germany", "Germany", "France", "France", "Spain"],
        "category": ["Tech", "Furniture", "Tech", "Furniture", "Tech"],
        "sales": [100.0, 200.0, 150.0, 300.0, 250.0],
        "quantity": [2, 4, 3, 6, 5]
    })

@pytest.fixture
def large_df():
    # 1000 rows
    np.random.seed(42)
    return pd.DataFrame({
        "id": range(1000),
        "sales": np.random.normal(100, 20, 1000),
        "group": np.random.choice(["A", "B", "C", "D"], 1000)
    })

def test_describe(df):
    query = {"operation": "describe", "columns": ["sales", "quantity"]}
    res = execute_query(df, query)
    assert res["operation"] == "describe"
    assert len(res["result"]) == 2
    cols = [r["column"] for r in res["result"]]
    assert "sales" in cols

def test_value_counts(df):
    query = {"operation": "value_counts", "column": "country", "top_n": 2}
    res = execute_query(df, query)
    assert len(res["result"]) == 2
    assert res["result"][0]["value"] in ["Germany", "France"]

def test_correlation(df):
    query = {"operation": "correlation", "columns": ["sales", "quantity"]}
    res = execute_query(df, query)
    assert "top_correlations" in res["result"]
    assert len(res["result"]["top_correlations"]) == 1
    assert res["result"]["top_correlations"][0]["var1"] == "sales"
    assert res["result"]["top_correlations"][0]["var2"] == "quantity"

def test_filter_eq(df):
    query = {
        "operation": "filter",
        "filters": [{"column": "country", "operator": "==", "value": "Germany"}]
    }
    res = execute_query(df, query)
    assert res["rows_after_filter"] == 2
    assert len(res["result"]) == 2
    assert res["result"][0]["country"] == "Germany"

def test_filter_multiple_and(df):
    query = {
        "operation": "filter",
        "logical_mode": "AND",
        "filters": [
            {"column": "country", "operator": "==", "value": "Germany"},
            {"column": "category", "operator": "==", "value": "Tech"}
        ]
    }
    res = execute_query(df, query)
    assert res["rows_after_filter"] == 1
    assert res["result"][0]["sales"] == 100.0

def test_groupby(df):
    query = {
        "operation": "groupby",
        "group_by": ["country"],
        "metric": "sales",
        "aggregation": "sum"
    }
    res = execute_query(df, query)
    assert res["total_groups"] == 3
    germany_res = next(r for r in res["result"] if r["country"] == "Germany")
    assert germany_res["sales_sum"] == 300.0

def test_top_n_combined(df):
    query = {
        "operation": "top_n",
        "filters": [{"column": "category", "operator": "!=", "value": "Furniture"}],
        "group_by": ["country"],
        "metric": "sales",
        "aggregation": "mean",
        "n": 2,
        "ascending": False
    }
    res = execute_query(df, query)
    assert res["rows_after_filter"] == 3 # Germany Tech, France Tech, Spain Tech
    assert len(res["result"]) == 2
    assert res["result"][0]["country"] == "Spain" # 250.0
    assert res["result"][1]["country"] == "France" # 150.0

def test_validation_invalid_column(df):
    with pytest.raises(ValueError) as excinfo:
        execute_query(df, {"operation": "describe", "columns": ["missing_col"]})
    assert "Columns not found" in str(excinfo.value)

def test_validation_invalid_operator(df):
    with pytest.raises(ValueError):
        execute_query(df, {"operation": "filter", "filters": [{"column": "sales", "operator": "magic", "value": 10}]})

def test_validation_invalid_agg(df):
    with pytest.raises(ValueError):
        execute_query(df, {"operation": "groupby", "group_by": "country", "metric": "sales", "aggregation": "magic"})

def test_categorical_mean(df):
    with pytest.raises(ValueError):
        execute_query(df, {"operation": "groupby", "group_by": "country", "metric": "category", "aggregation": "mean"})

def test_large_df_output_limit(large_df):
    query = {"operation": "filter", "filters": [{"column": "sales", "operator": ">", "value": 0}]}
    res = execute_query(large_df, query)
    assert res["rows_after_filter"] == 1000
    assert len(res["result"]) == MAX_ROWS_RETURNED
