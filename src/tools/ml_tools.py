import pandas as pd
from typing import Dict, Any, Optional

from src.ml.problem_detection import suggest_targets, detect_problem_type as _detect_problem_type
from src.ml.training import compare_models as _compare_models, train_model as _train_model
from src.tools.analytics_tools import _format_success, _format_error
from src.core.context import AppContext

def get_suggested_targets(context: AppContext) -> Dict[str, Any]:
    """
    Suggest plausible prediction targets.
    """
    if not context.has_dataset():
        return _format_error("get_suggested_targets", "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        targets = suggest_targets(context.get_dataframe())
        return _format_success("get_suggested_targets", {"targets": targets})
    except Exception as e:
        return _format_error("get_suggested_targets", str(e))

def detect_problem_type(context: AppContext, target_column: str) -> Dict[str, Any]:
    """
    Determine classification/regression/unsupported problem type for a target.
    """
    if not context.has_dataset():
        return _format_error("detect_problem_type", "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        result = _detect_problem_type(context.get_dataframe(), target_column)
        return _format_success("detect_problem_type", result)
    except Exception as e:
        return _format_error("detect_problem_type", str(e))

def compare_models(context: AppContext, target_column: str) -> Dict[str, Any]:
    """
    Compare candidate models using cross-validation.
    """
    if not context.has_dataset():
        return _format_error("compare_models", "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        result = _compare_models(context.get_dataframe(), target_column)
        return _format_success("compare_models", result)
    except Exception as e:
        return _format_error("compare_models", str(e))

def train_model(context: AppContext, target_column: str, model_name: str) -> Dict[str, Any]:
    """
    Train a selected model and evaluate it on the held-out test set.
    """
    if not context.has_dataset():
        return _format_error("train_model", "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        result = _train_model(context.get_dataframe(), target_column, model_name)
        return _format_success("train_model", result)
    except Exception as e:
        return _format_error("train_model", str(e))

def explain_model(context: AppContext, target_column: str, model_name: str) -> Dict[str, Any]:
    """
    Return feature importance / explainability information by training a model.
    """
    if not context.has_dataset():
        return _format_error("explain_model", "No dataset is currently loaded.", "DatasetNotLoaded")
    try:
        result = _train_model(context.get_dataframe(), target_column, model_name)
        feature_importance = result.get("feature_importance", [])
        if not feature_importance:
             return _format_error("explain_model", f"Model '{model_name}' does not support feature importance.")
             
        return _format_success("explain_model", {"feature_importance": feature_importance})
    except Exception as e:
        return _format_error("explain_model", str(e))
