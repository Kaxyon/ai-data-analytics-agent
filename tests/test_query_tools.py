import pytest
import pandas as pd

from src.core.context import AppContext
from src.tools.query_tools import filter_data, aggregate_data, rank_data, value_counts, correlation

@pytest.fixture
def ctx():
    df = pd.DataFrame({
        "A": [1, 2, 3, 4],
        "B": ["x", "y", "x", "y"],
        "C": [10.5, 20.1, 15.2, 5.0]
    })
    return AppContext(df)

def test_filter_data(ctx):
    filters = [{"column": "B", "operator": "==", "value": "x"}]
    res = filter_data(ctx, filters)
    assert res["status"] == "success"
    assert res["result"]["operation"] == "filter"
    assert res["result"]["rows_after_filter"] == 2

def test_aggregate_data(ctx):
    res = aggregate_data(ctx, metric="C", aggregation="mean", group_by="B")
    assert res["status"] == "success"
    assert res["result"]["operation"] == "groupby"
    assert res["result"]["total_groups"] == 2

def test_rank_data(ctx):
    res = rank_data(ctx, group_by="B", metric="C", aggregation="sum", n=1, ascending=False)
    assert res["status"] == "success"
    assert res["result"]["operation"] == "top_n"
    assert len(res["result"]["result"]) == 1

def test_value_counts(ctx):
    res = value_counts(ctx, column="B")
    assert res["status"] == "success"
    assert res["result"]["operation"] == "value_counts"
    assert res["result"]["result"][0]["value"] in ["x", "y"]

def test_correlation(ctx):
    res = correlation(ctx)
    assert res["status"] == "success"
    assert res["result"]["operation"] == "correlation"

def test_aggregate_invalid(ctx):
    res = aggregate_data(ctx, metric="B", aggregation="mean")
    assert res["status"] == "error"
    assert "ValidationError" in res["error"]["type"]

def test_missing_column(ctx):
    res = value_counts(ctx, column="missing")
    assert res["status"] == "error"
    assert "ValidationError" in res["error"]["type"]
