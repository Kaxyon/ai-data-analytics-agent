from src.tools.analytics_tools import profile_dataset, run_eda, analyze_trends, detect_anomalies
from src.tools.ml_tools import get_suggested_targets, detect_problem_type, compare_models, train_model, explain_model
from src.tools.query_tools import filter_data, aggregate_data, rank_data, value_counts, correlation

TOOL_FUNCTIONS = {
    "profile_dataset": profile_dataset,
    "run_eda": run_eda,
    "analyze_trends": analyze_trends,
    "detect_anomalies": detect_anomalies,
    "get_suggested_targets": get_suggested_targets,
    "detect_problem_type": detect_problem_type,
    "compare_models": compare_models,
    "train_model": train_model,
    "explain_model": explain_model,
    "filter_data": filter_data,
    "aggregate_data": aggregate_data,
    "rank_data": rank_data,
    "value_counts": value_counts,
    "correlation": correlation
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "profile_dataset",
            "description": "Provide a concise overview of the currently loaded dataset, including rows, columns, data types, and missing values.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_eda",
            "description": "Run exploratory data analysis on the dataset to get numeric and categorical summaries.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_trends",
            "description": "Run trend analysis. If columns are not specified, it returns candidates to choose from.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_column": {"type": "string", "description": "Explicit datetime column to use"},
                    "metric_column": {"type": "string", "description": "Explicit numeric metric column to use"},
                    "frequency": {"type": "string", "description": "Resampling frequency (e.g., 'ME', 'D', 'W')"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "detect_anomalies",
            "description": "Detect anomalies. If columns are not specified, it returns candidates to choose from.",
            "parameters": {
                "type": "object",
                "properties": {
                    "method": {"type": "string", "description": "Method to use, e.g., 'zscore', 'isolation_forest'"},
                    "columns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of specific numeric columns to analyze"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_suggested_targets",
            "description": "Suggest plausible prediction targets for Machine Learning.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "detect_problem_type",
            "description": "Determine classification/regression/unsupported problem type for a target.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_column": {"type": "string", "description": "The target column name"}
                },
                "required": ["target_column"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_models",
            "description": "Compare candidate models using cross-validation on a target.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_column": {"type": "string", "description": "The target column name"}
                },
                "required": ["target_column"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "train_model",
            "description": "Train a selected model on a target and evaluate it on a held-out test set.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_column": {"type": "string", "description": "The target column name"},
                    "model_name": {"type": "string", "description": "The name of the model to train (e.g., 'RandomForest', 'LogisticRegression')"}
                },
                "required": ["target_column", "model_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "explain_model",
            "description": "Return feature importance / explainability information for a model.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_column": {"type": "string", "description": "The target column name"},
                    "model_name": {"type": "string", "description": "The name of the model to train and explain"}
                },
                "required": ["target_column", "model_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "filter_data",
            "description": "Filter rows using explicit conditions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filters": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "column": {"type": "string"},
                                "operator": {"type": "string", "description": "==, !=, >, >=, <, <=, in, not_in, contains, between"},
                                "value": {}
                            },
                            "required": ["column", "operator", "value"]
                        }
                    }
                },
                "required": ["filters"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "aggregate_data",
            "description": "Calculate count, sum, mean, median, min, max, or std for a numeric metric, optionally grouped by one or more categorical columns.",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_by": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Columns to group by"
                    },
                    "metric": {"type": "string", "description": "Numeric column to aggregate"},
                    "aggregation": {"type": "string", "description": "count, sum, mean, median, min, max, std"}
                },
                "required": ["aggregation"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "rank_data",
            "description": "Find top/bottom groups or rows based on a metric.",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_by": {"type": "string", "description": "Column to group by"},
                    "metric": {"type": "string", "description": "Metric to rank by"},
                    "aggregation": {"type": "string", "description": "Aggregation function (e.g. sum, mean)"},
                    "n": {"type": "integer", "description": "Number of rows to return"},
                    "ascending": {"type": "boolean", "description": "Sort order"}
                },
                "required": ["group_by", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "value_counts",
            "description": "Count categorical values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "column": {"type": "string", "description": "Categorical column to count"},
                    "n": {"type": "integer", "description": "Top N categories to return"}
                },
                "required": ["column"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "correlation",
            "description": "Analyze relationships between numeric columns.",
            "parameters": {
                "type": "object",
                "properties": {
                    "columns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of numeric columns. If empty, uses all numeric columns."
                    }
                }
            }
        }
    }
]
