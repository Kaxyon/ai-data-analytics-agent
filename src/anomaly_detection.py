# src/anomaly_detection.py
import pandas as pd
import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from typing import Dict, Any, List, Optional

def anomaly_summary(
    df: pd.DataFrame, 
    features: Optional[List[str]] = None,
    method: str = "both"
) -> Dict[str, Any]:
    """
    Detects anomalies using Z-score and Isolation Forest.
    """
    # Identify numeric features
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    candidate_features = [col for col in numeric_cols if not str(col).lower().endswith(('id', '_id'))]

    if features is None:
        features = candidate_features
    else:
        # filter out non-existent
        features = [f for f in features if f in numeric_cols]

    if not features:
        return {
            "status": "error",
            "message": "Anomaly detection unavailable: no suitable numeric features.",
            "zscore_anomalies_count": 0,
            "isolation_forest_anomalies_count": 0
        }

    results = {
        "status": "success",
        "observations_count": len(df),
        "features_used": features,
        "methods_used": []
    }
    
    # Clean data for anomaly detection (drop NAs in selected features)
    clean_df = df.dropna(subset=features).copy()
    if clean_df.empty:
         return {
             "status": "error", 
             "message": "No valid data after dropping missing values.",
             "zscore_anomalies_count": 0,
             "isolation_forest_anomalies_count": 0
         }

    if method in ["zscore", "both"]:
        # Z-score: anomaly if any feature has z-score > 3
        z_scores = np.abs(stats.zscore(clean_df[features]))
        is_anomaly_z = (z_scores > 3).any(axis=1)
        z_anomalies = clean_df[is_anomaly_z]
        
        results["methods_used"].append("zscore")
        results["zscore"] = {
            "anomaly_count": len(z_anomalies),
            "anomaly_percentage": round(len(z_anomalies) / len(clean_df) * 100, 2),
            "top_anomalies": z_anomalies[features].head(5).to_dict(orient="index")
        }
        # For backward compatibility with Streamlit
        results["zscore_anomalies_count"] = len(z_anomalies)
        results["top_zscore_anomalies"] = z_anomalies[features].head(5).to_dict()

    if method in ["isolation_forest", "both"]:
        # Isolation Forest
        clf = IsolationForest(contamination=0.05, random_state=42)
        preds = clf.fit_predict(clean_df[features])
        # -1 indicates anomaly
        is_anomaly_if = preds == -1
        if_anomalies = clean_df[is_anomaly_if]
        
        results["methods_used"].append("isolation_forest")
        results["isolation_forest"] = {
            "anomaly_count": len(if_anomalies),
            "anomaly_percentage": round(len(if_anomalies) / len(clean_df) * 100, 2),
            "top_anomalies": if_anomalies[features].head(5).to_dict(orient="index")
        }
        # For backward compatibility
        results["isolation_forest_anomalies_count"] = len(if_anomalies)
        results["top_iforest_anomalies"] = if_anomalies[features].head(5).to_dict()

    return results