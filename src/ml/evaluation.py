import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, mean_absolute_percentage_error

def evaluate_classification(y_true, y_pred, y_proba=None, is_multiclass=False) -> dict:
    metrics = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist()
    }
    
    if is_multiclass:
        metrics["precision"] = float(precision_score(y_true, y_pred, average='weighted', zero_division=0))
        metrics["recall"] = float(recall_score(y_true, y_pred, average='weighted', zero_division=0))
        metrics["f1"] = float(f1_score(y_true, y_pred, average='weighted', zero_division=0))
        if y_proba is not None:
            try:
                metrics["roc_auc"] = float(roc_auc_score(y_true, y_proba, multi_class='ovr'))
            except Exception:
                pass
    else:
        metrics["precision"] = float(precision_score(y_true, y_pred, zero_division=0))
        metrics["recall"] = float(recall_score(y_true, y_pred, zero_division=0))
        metrics["f1"] = float(f1_score(y_true, y_pred, zero_division=0))
        if y_proba is not None:
            try:
                if y_proba.ndim == 2 and y_proba.shape[1] == 2:
                    y_proba = y_proba[:, 1]
                metrics["roc_auc"] = float(roc_auc_score(y_true, y_proba))
            except Exception:
                pass
    return metrics

def evaluate_regression(y_true, y_pred) -> dict:
    metrics = {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred))
    }
    
    try:
        metrics["mape"] = float(mean_absolute_percentage_error(y_true, y_pred))
    except Exception:
        pass
        
    return metrics

def get_feature_importance(model, preprocessor, feature_dict) -> list:
    """Return list of dicts with feature importance if tree-based model."""
    try:
        if not hasattr(model, "feature_importances_"):
            return []
            
        importances = model.feature_importances_
        
        feature_names = []
        
        if 'num' in preprocessor.named_transformers_:
            num_features = []
            num_features.extend(feature_dict["numeric"])
            for col in feature_dict["datetime"]:
                num_features.extend([f"{col}_year", f"{col}_month", f"{col}_day", f"{col}_dayofweek"])
            feature_names.extend(num_features)
            
        if 'cat' in preprocessor.named_transformers_:
            cat_transformer = preprocessor.named_transformers_['cat']
            onehot = cat_transformer.named_steps['onehot']
            cat_features = onehot.get_feature_names_out(feature_dict["categorical"])
            feature_names.extend(cat_features)
            
        if len(feature_names) == len(importances):
            fi_list = [{"feature": fn, "importance": float(imp)} for fn, imp in zip(feature_names, importances)]
            fi_list = sorted(fi_list, key=lambda x: x["importance"], reverse=True)
            return fi_list
    except Exception as e:
        print("Feature importance error:", e)
        pass
    return []
