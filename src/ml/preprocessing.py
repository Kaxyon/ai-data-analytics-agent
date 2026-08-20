import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

def get_feature_columns(df: pd.DataFrame, target_column: str) -> dict:
    features = [col for col in df.columns if col != target_column]
    
    numeric_cols = []
    categorical_cols = []
    datetime_cols = []
    
    for col in features:
        # Exclude IDs
        if str(col).lower().endswith(('id', '_id')):
            continue
        if df[col].nunique() == len(df) and len(df) > 1 and not pd.api.types.is_float_dtype(df[col]):
            continue
            
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            datetime_cols.append(col)
        elif pd.api.types.is_numeric_dtype(df[col]):
            numeric_cols.append(col)
        elif pd.api.types.is_object_dtype(df[col]) or isinstance(df[col].dtype, pd.CategoricalDtype) or pd.api.types.is_string_dtype(df[col]):
            # Skip high cardinality
            if df[col].nunique() < 50:
                categorical_cols.append(col)
                
    return {
        "numeric": numeric_cols,
        "categorical": categorical_cols,
        "datetime": datetime_cols
    }

def extract_datetime_features(df: pd.DataFrame, datetime_cols: list) -> pd.DataFrame:
    df_out = df.copy()
    for col in datetime_cols:
        if col in df_out.columns:
            df_out[f"{col}_year"] = df_out[col].dt.year
            df_out[f"{col}_month"] = df_out[col].dt.month
            df_out[f"{col}_day"] = df_out[col].dt.day
            df_out[f"{col}_dayofweek"] = df_out[col].dt.dayofweek
            df_out = df_out.drop(columns=[col])
    return df_out

def build_preprocessor(feature_dict: dict) -> ColumnTransformer:
    numeric_features = list(feature_dict["numeric"])
    for col in feature_dict["datetime"]:
        numeric_features.extend([f"{col}_year", f"{col}_month", f"{col}_day", f"{col}_dayofweek"])
        
    categorical_features = list(feature_dict["categorical"])
    
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])

    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
    ])

    transformers = []
    if numeric_features:
        transformers.append(('num', numeric_transformer, numeric_features))
    if categorical_features:
        transformers.append(('cat', categorical_transformer, categorical_features))
        
    preprocessor = ColumnTransformer(transformers=transformers, remainder='drop')
    return preprocessor
