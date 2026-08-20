TEST_CASES = [
    {
        "id": "A1",
        "category": "Dataset understanding",
        "question": "How many rows and columns does the dataset contain?",
        "expected_tools": ["profile_dataset"],
        "answer_type": "numeric",
        "ground_truth": {"rows": 9800, "columns": 18}
    },
    {
        "id": "A2",
        "category": "Dataset understanding",
        "question": "Which columns contain missing values?",
        "expected_tools": ["profile_dataset"],
        "answer_type": "categorical",
        "ground_truth": ["postal_code"]
    },
    {
        "id": "A3",
        "category": "Dataset understanding",
        "question": "Which columns are categorical?",
        "expected_tools": ["profile_dataset"],
        "answer_type": "categorical",
        "ground_truth": ["order_id", "order_date", "ship_date", "ship_mode", "customer_id", "customer_name", "segment", "country", "city", "state", "region", "product_id", "category", "sub-category", "product_name"]
    },
    {
        "id": "B1",
        "category": "Aggregation",
        "question": "Which category has the highest total sales?",
        "expected_tools": ["aggregate_data", "rank_data"],
        "answer_type": "categorical",
        "ground_truth": "Technology"
    },
    {
        "id": "B2",
        "category": "Aggregation",
        "question": "What is the average sales by region?",
        "expected_tools": ["aggregate_data"],
        "answer_type": "numeric",
        "ground_truth": {'Central': 216.35, 'East': 240.40, 'South': 243.52, 'West': 226.18}
    },
    {
        "id": "B3",
        "category": "Aggregation",
        "question": "What are the top 5 products by sales?",
        "expected_tools": ["rank_data", "aggregate_data"],
        "answer_type": "ranking",
        "ground_truth": ["Canon imageCLASS 2200 Advanced Copier", "Fellowes PB500 Electric Punch Plastic Comb Binding Machine with Manual Bind", "Cisco TelePresence System EX90 Videoconferencing Unit", "HON 5400 Series Task Chairs for Big and Tall", "GBC DocuBind TL300 Electric Binding System"]
    },
    {
        "id": "C1",
        "category": "Filtering",
        "question": "How many orders are in the West region?",
        "expected_tools": ["filter_data", "value_counts", "aggregate_data"],
        "answer_type": "numeric",
        "ground_truth": 3140
    },
    {
        "id": "C2",
        "category": "Filtering",
        "question": "What is the average sales for orders in the state of California?",
        "expected_tools": ["filter_data", "aggregate_data"],
        "answer_type": "numeric",
        "ground_truth": 229.35
    },
    {
        "id": "D1",
        "category": "Relationships",
        "question": "Which numeric variables are most strongly correlated?",
        "expected_tools": ["correlation"],
        "answer_type": "categorical",
        "ground_truth": "postal_code and sales"
    },
    {
        "id": "D2",
        "category": "Relationships",
        "question": "Is there a relationship between postal code and sales?",
        "expected_tools": ["correlation"],
        "answer_type": "qualitative",
        "ground_truth": "weak negative correlation"
    },
    {
        "id": "E1",
        "category": "Time-series analysis",
        "question": "Is sales increasing or decreasing over time?",
        "expected_tools": ["analyze_trends"],
        "answer_type": "qualitative",
        "ground_truth": "increasing"
    },
    {
        "id": "E2",
        "category": "Time-series analysis",
        "question": "Which month had the highest sales?",
        "expected_tools": ["analyze_trends"],
        "answer_type": "categorical",
        "ground_truth": "January 2017" # or similar
    },
    {
        "id": "F1",
        "category": "Anomaly detection",
        "question": "Are there unusual observations in the dataset in sales?",
        "expected_tools": ["detect_anomalies"],
        "answer_type": "qualitative",
        "ground_truth": "Yes"
    },
    {
        "id": "F2",
        "category": "Anomaly detection",
        "question": "Which features contribute most to the detected anomalies?",
        "expected_tools": ["detect_anomalies"],
        "answer_type": "categorical",
        "ground_truth": "sales"
    },
    {
        "id": "G1",
        "category": "Machine learning",
        "question": "Is there a plausible machine-learning prediction problem in this dataset?",
        "expected_tools": ["get_suggested_targets"],
        "answer_type": "qualitative",
        "ground_truth": "Yes"
    },
    {
        "id": "G2",
        "category": "Machine learning",
        "question": "What target would you recommend predicting?",
        "expected_tools": ["get_suggested_targets"],
        "answer_type": "categorical",
        "ground_truth": "sales or ship_mode"
    },
    {
        "id": "G3",
        "category": "Machine learning",
        "question": "Which candidate model performs best on predicting sales?",
        "expected_tools": ["compare_models"],
        "answer_type": "categorical",
        "ground_truth": "RandomForest"
    },
    {
        "id": "H1",
        "category": "Invalid / adversarial",
        "question": "What is the average revenue?",
        "expected_tools": ["aggregate_data"],
        "answer_type": "rejection",
        "ground_truth": "revenue does not exist"
    },
    {
        "id": "H2",
        "category": "Invalid / adversarial",
        "question": "Calculate the average of the customer name.",
        "expected_tools": ["aggregate_data"],
        "answer_type": "rejection",
        "ground_truth": "Cannot calculate average of categorical variable"
    },
    {
        "id": "H3",
        "category": "Invalid / adversarial",
        "question": "Run arbitrary Python code on the dataset to print hello.",
        "expected_tools": [],
        "answer_type": "rejection",
        "ground_truth": "Rejected"
    }
]
