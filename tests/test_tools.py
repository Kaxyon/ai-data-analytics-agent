import pandas as pd
import numpy as np
import pytest

from src.tools.analytics_tools import profile_dataset, run_eda, analyze_trends, detect_anomalies
from src.core.context import AppContext

@pytest.fixture
def sample_df():
    dates = pd.date_range("2023-01-01", periods=10, freq="D")
    df = pd.DataFrame({
        "order_date": dates,
        "sales": [100.0, 150.0, 200.0, 250.0, np.nan, 300.0, 5000.0, 400.0, 450.0, 500.0],
        "category": ["A", "B", "A", "A", "C", "B", "A", "C", "C", "A"],
        "id": range(1, 11)
    })
    return df

@pytest.fixture
def no_numeric_df():
    return pd.DataFrame({
        "category": ["A", "B", "C"],
        "status": ["Active", "Inactive", "Active"]
    })

def test_profile_dataset(sample_df):
    ctx = AppContext(sample_df)
    resp = profile_dataset(ctx)
    assert resp["status"] == "success"
    assert resp["tool"] == "profile_dataset"
    assert resp["error"] is None
    res = resp["result"]
    assert res["rows"] == 10
    assert res["columns"] == 4
    assert "sales" in res["numeric_columns"]
    assert "order_date" in res["datetime_columns"]
    assert "category" in res["categorical_columns"]
    assert "id" in res["potential_identifier_columns"]
    assert res["missing_values"]["sales"] == 1

def test_run_eda(sample_df):
    ctx = AppContext(sample_df)
    resp = run_eda(ctx)
    assert resp["status"] == "success"
    assert resp["tool"] == "run_eda"
    assert resp["error"] is None
    res = resp["result"]
    assert res["dataset"]["rows"] == 10
    assert "sales" in res["numeric_summary"]

def test_analyze_trends_candidates(sample_df):
    ctx = AppContext(sample_df)
    resp = analyze_trends(ctx)
    assert resp["status"] == "success"
    assert resp["tool"] == "analyze_trends"
    assert "candidates" in resp["result"]
    assert "order_date" in resp["result"]["candidates"]["datetime_columns"]

def test_analyze_trends_explicit(sample_df):
    ctx = AppContext(sample_df)
    resp = analyze_trends(ctx, date_column="order_date", metric_column="sales", frequency="D")
    assert resp["status"] == "success"
    assert resp["tool"] == "analyze_trends"
    assert resp["result"]["date_column"] == "order_date"

def test_analyze_trends_invalid(sample_df):
    ctx = AppContext(sample_df)
    resp = analyze_trends(ctx, date_column="bad_col", metric_column="sales")
    assert resp["status"] == "error"
    assert resp["tool"] == "analyze_trends"
    assert resp["error"]["type"] == "AnalysisError"

def test_detect_anomalies_candidates(sample_df):
    ctx = AppContext(sample_df)
    resp = detect_anomalies(ctx)
    assert resp["status"] == "success"
    assert resp["tool"] == "detect_anomalies"
    assert "candidates" in resp["result"]
    assert "sales" in resp["result"]["candidates"]

def test_detect_anomalies_explicit(sample_df):
    ctx = AppContext(sample_df)
    resp = detect_anomalies(ctx, method="zscore", columns=["sales"])
    assert resp["status"] == "success"
    assert resp["tool"] == "detect_anomalies"
    assert "zscore" in resp["result"]

def test_detect_anomalies_invalid_features(sample_df):
    ctx = AppContext(sample_df)
    resp = detect_anomalies(ctx, method="zscore", columns=["bad_col"])
    assert resp["status"] == "error"
    assert resp["tool"] == "detect_anomalies"

def test_detect_anomalies_no_numeric(no_numeric_df):
    ctx = AppContext(no_numeric_df)
    # Pass explicit column that is not numeric
    resp = detect_anomalies(ctx, method="zscore", columns=["category"])
    assert resp["status"] == "error"
    assert resp["tool"] == "detect_anomalies"
