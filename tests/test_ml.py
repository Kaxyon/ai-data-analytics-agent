import pandas as pd
import numpy as np
import pytest

from src.tools.ml_tools import get_suggested_targets, detect_problem_type, compare_models, train_model, explain_model
from src.core.context import AppContext

@pytest.fixture
def classification_df():
    np.random.seed(42)
    return pd.DataFrame({
        "feature1": np.random.normal(0, 1, 100),
        "feature2": np.random.normal(0, 1, 100),
        "category": np.random.choice(["A", "B", "C"], 100),
        "target": np.random.choice([0, 1], 100), # binary
        "id": range(100)
    })

@pytest.fixture
def regression_df():
    np.random.seed(42)
    return pd.DataFrame({
        "feature1": np.random.normal(0, 1, 100),
        "feature2": np.random.normal(0, 1, 100),
        "category": np.random.choice(["X", "Y"], 100),
        "target": np.random.normal(50, 10, 100), # continuous
        "id": range(100)
    })

@pytest.fixture
def leakage_df():
    np.random.seed(42)
    target = np.random.choice([0, 1], 200)
    feature1 = np.random.normal(0, 1, 200)
    
    df = pd.DataFrame({
        "feature1": feature1,
        "feature2": np.random.normal(0, 1, 200),
        "target": target
    })
    return df

def test_suggest_targets(classification_df, regression_df):
    c_resp = get_suggested_targets(AppContext(classification_df))
    assert c_resp["status"] == "success"
    c_targets = [t["column"] for t in c_resp["result"]["targets"]]
    assert "target" in c_targets
    assert "id" not in c_targets

    r_resp = get_suggested_targets(AppContext(regression_df))
    assert r_resp["status"] == "success"
    r_targets = [t["column"] for t in r_resp["result"]["targets"]]
    assert "target" in r_targets
    assert "id" not in r_targets

def test_detect_problem_type(classification_df, regression_df):
    resp_c = detect_problem_type(AppContext(classification_df), "target")
    assert resp_c["result"]["problem_type"] == "binary_classification"

    resp_r = detect_problem_type(AppContext(regression_df), "target")
    assert resp_r["result"]["problem_type"] == "regression"

    resp_inv = detect_problem_type(AppContext(classification_df), "bad_col")
    assert resp_inv["result"]["problem_type"] == "unsupported"

def test_train_model_classification(classification_df):
    resp = train_model(AppContext(classification_df), "target", "RandomForest")
    assert resp["status"] == "success"
    res = resp["result"]
    assert res["model_name"] == "RandomForest"
    assert "accuracy" in res["metrics"]
    assert res["imbalance_info"] is not None

def test_train_model_regression(regression_df):
    resp = train_model(AppContext(regression_df), "target", "RandomForest")
    assert resp["status"] == "success"
    res = resp["result"]
    assert res["model_name"] == "RandomForest"
    assert "rmse" in res["metrics"]
    assert res["imbalance_info"] is None

def test_compare_models_classification(classification_df):
    resp = compare_models(AppContext(classification_df), "target")
    assert resp["status"] == "success"
    comp = resp["result"]["model_comparison"]
    assert "DummyClassifier" in comp
    assert "LogisticRegression" in comp
    assert "RandomForest" in comp
    assert len(comp["RandomForest"]["fold_scores"]) == 5

def test_compare_models_regression(regression_df):
    resp = compare_models(AppContext(regression_df), "target")
    assert resp["status"] == "success"
    comp = resp["result"]["model_comparison"]
    assert "DummyRegressor" in comp
    assert "Ridge" in comp
    assert "RandomForest" in comp

def test_explain_model(classification_df):
    resp = explain_model(AppContext(classification_df), "target", "RandomForest")
    assert resp["status"] == "success"
    assert len(resp["result"]["feature_importance"]) > 0
    assert "feature" in resp["result"]["feature_importance"][0]

def test_explain_model_unsupported(classification_df):
    resp = explain_model(AppContext(classification_df), "target", "DummyClassifier")
    assert resp["status"] == "error"

def test_data_leakage_prevention(leakage_df):
    resp = train_model(AppContext(leakage_df), "target", "RandomForest")
    assert resp["status"] == "success"
    acc = resp["result"]["metrics"]["accuracy"]
    assert acc < 0.9
