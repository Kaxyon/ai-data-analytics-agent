import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, KFold
from sklearn.metrics import accuracy_score, r2_score

from src.ml.problem_detection import detect_problem_type
from src.ml.preprocessing import get_feature_columns, extract_datetime_features, build_preprocessor
from src.ml.models import get_models
from src.ml.evaluation import evaluate_classification, evaluate_regression, get_feature_importance

def train_model(df: pd.DataFrame, target_column: str, model_name: str, test_size: float = 0.2, random_state: int = 42) -> dict:
    problem_info = detect_problem_type(df, target_column)
    problem_type = problem_info["problem_type"]
    
    if problem_type == "unsupported":
        raise ValueError(f"Unsupported problem type for target '{target_column}'")
        
    models = get_models(problem_type, random_state=random_state)
    if model_name not in models:
        raise ValueError(f"Model '{model_name}' not supported for {problem_type}")
        
    model = models[model_name]
    
    is_classification = problem_type in ["binary_classification", "multiclass_classification"]
    is_multiclass = problem_type == "multiclass_classification"
    
    feature_dict = get_feature_columns(df, target_column)
    
    if not feature_dict["numeric"] and not feature_dict["categorical"] and not feature_dict["datetime"]:
        raise ValueError("No valid features found for training.")

    clean_df = df.dropna(subset=[target_column]).copy()
    
    if is_classification:
        class_counts = clean_df[target_column].value_counts()
        minority_pct = class_counts.min() / len(clean_df)
        imbalance_info = {
            "class_distribution": {str(k): int(v) for k, v in class_counts.items()},
            "minority_class_percentage": float(minority_pct)
        }
        stratify_col = clean_df[target_column]
    else:
        imbalance_info = None
        stratify_col = None

    # Train/test split before fitting preprocessor (Prevent Leakage)
    X = clean_df.drop(columns=[target_column])
    y = clean_df[target_column]
    
    # Determine stratify dynamically: if any class has < 2 samples, we can't stratify
    if is_classification and clean_df[target_column].value_counts().min() < 2:
        stratify_col = None

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=stratify_col)
    
    X_train = extract_datetime_features(X_train, feature_dict["datetime"])
    X_test = extract_datetime_features(X_test, feature_dict["datetime"])
    
    preprocessor = build_preprocessor(feature_dict)
    
    X_train_processed = preprocessor.fit_transform(X_train)
    X_test_processed = preprocessor.transform(X_test)
    
    model.fit(X_train_processed, y_train)
    
    y_pred = model.predict(X_test_processed)
    
    if is_classification:
        try:
            y_proba = model.predict_proba(X_test_processed)
        except Exception:
            y_proba = None
        metrics = evaluate_classification(y_test, y_pred, y_proba, is_multiclass=is_multiclass)
    else:
        metrics = evaluate_regression(y_test, y_pred)
        
    importance = get_feature_importance(model, preprocessor, feature_dict)
    
    return {
        "model_name": model_name,
        "problem_type": problem_type,
        "metrics": metrics,
        "imbalance_info": imbalance_info,
        "feature_importance": importance,
        "n_train": len(X_train),
        "n_test": len(X_test)
    }

def compare_models(df: pd.DataFrame, target_column: str, random_state: int = 42) -> dict:
    problem_info = detect_problem_type(df, target_column)
    problem_type = problem_info["problem_type"]
    
    if problem_type == "unsupported":
        raise ValueError(f"Unsupported problem type for target '{target_column}'")
        
    models = get_models(problem_type, random_state=random_state)
    is_classification = problem_type in ["binary_classification", "multiclass_classification"]
    
    feature_dict = get_feature_columns(df, target_column)
    if not feature_dict["numeric"] and not feature_dict["categorical"] and not feature_dict["datetime"]:
        raise ValueError("No valid features found for training.")

    clean_df = df.dropna(subset=[target_column]).copy()
    X = clean_df.drop(columns=[target_column])
    y = clean_df[target_column]
    
    stratify_col = y if is_classification and clean_df[target_column].value_counts().min() >= 2 else None
    
    if is_classification:
        X_train, _, y_train, _ = train_test_split(X, y, test_size=0.2, random_state=random_state, stratify=stratify_col)
        # Use simple KFold if stratification is impossible across 5 folds
        if stratify_col is not None and y_train.value_counts().min() >= 5:
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
        else:
            cv = KFold(n_splits=5, shuffle=True, random_state=random_state)
    else:
        X_train, _, y_train, _ = train_test_split(X, y, test_size=0.2, random_state=random_state)
        cv = KFold(n_splits=5, shuffle=True, random_state=random_state)
        
    X_train = extract_datetime_features(X_train, feature_dict["datetime"])
    
    results = {}
    
    for name, model in models.items():
        fold_scores = []
        for train_idx, val_idx in cv.split(X_train, y_train):
            X_fold_train, X_fold_val = X_train.iloc[train_idx], X_train.iloc[val_idx]
            y_fold_train, y_fold_val = y_train.iloc[train_idx], y_train.iloc[val_idx]
            
            preprocessor = build_preprocessor(feature_dict)
            X_fold_train_p = preprocessor.fit_transform(X_fold_train)
            X_fold_val_p = preprocessor.transform(X_fold_val)
            
            model.fit(X_fold_train_p, y_fold_train)
            y_pred = model.predict(X_fold_val_p)
            
            if is_classification:
                acc = accuracy_score(y_fold_val, y_pred)
                fold_scores.append(float(acc))
            else:
                r2 = r2_score(y_fold_val, y_pred)
                fold_scores.append(float(r2))
                
        results[name] = {
            "mean_score": float(np.mean(fold_scores)),
            "std_score": float(np.std(fold_scores)),
            "metric": "accuracy" if is_classification else "r2",
            "fold_scores": fold_scores
        }
        
    return {
        "problem_type": problem_type,
        "model_comparison": results
    }
