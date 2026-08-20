from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

def get_models(problem_type: str, random_state: int = 42) -> dict:
    if problem_type in ["binary_classification", "multiclass_classification"]:
        return {
            "DummyClassifier": DummyClassifier(strategy="prior"),
            "LogisticRegression": LogisticRegression(max_iter=1000, random_state=random_state),
            "RandomForest": RandomForestClassifier(random_state=random_state)
        }
    elif problem_type == "regression":
        return {
            "DummyRegressor": DummyRegressor(strategy="mean"),
            "Ridge": Ridge(random_state=random_state),
            "RandomForest": RandomForestRegressor(random_state=random_state)
        }
    else:
        return {}
