import pandas as pd
import numpy as np
import pytest
from src.data_loader import load_data
from src.eda import basic_eda
from src.trend_analysis import sales_trend_analysis
from src.anomaly_detection import anomaly_summary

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
def no_date_df():
    return pd.DataFrame({
        "sales": [10.0, 20.0, 30.0],
        "category": ["A", "B", "C"]
    })

def test_data_loader(tmp_path, sample_df):
    file_path = tmp_path / "test.csv"
    sample_df.to_csv(file_path, index=False)
    
    df, metadata = load_data(str(file_path))
    assert len(df) == 10
    assert metadata["row_count"] == 10
    assert "order_date" in metadata["datetime_columns"]
    assert "sales" in metadata["numeric_columns"]

def test_basic_eda(sample_df):
    eda = basic_eda(sample_df)
    assert eda["dataset"]["rows"] == 10
    assert eda["dataset"]["columns"] == 4
    assert "sales" in eda["numeric_summary"]
    assert "category" in eda["categorical_summary"]

def test_trend_analysis_success(sample_df):
    trends = sales_trend_analysis(sample_df, freq="D")
    assert trends["status"] == "success"
    assert trends["date_column"] == "order_date"
    assert trends["metric_column"] == "sales"
    assert "trend" in trends

def test_trend_analysis_no_date(no_date_df):
    trends = sales_trend_analysis(no_date_df)
    assert trends["status"] == "error"
    assert "no suitable datetime column" in trends["message"].lower()

def test_anomaly_detection(sample_df):
    anomalies = anomaly_summary(sample_df)
    assert anomalies["status"] == "success"
    assert "zscore" in anomalies
    assert "isolation_forest" in anomalies
