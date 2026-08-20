import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app
from app.core.config import settings

client = TestClient(app)

def test_health_no_auth_required():
    settings.API_KEY = "test_key"
    res = client.get("/health")
    assert res.status_code == 200
    settings.API_KEY = ""

def test_missing_api_key():
    settings.API_KEY = "test_key"
    res = client.post("/api/v1/datasets", files={"file": ("test.csv", b"A\n1", "text/csv")})
    assert res.status_code == 401
    assert "missing" in res.json()["error"]["message"].lower()
    settings.API_KEY = ""

def test_invalid_api_key():
    settings.API_KEY = "test_key"
    res = client.post("/api/v1/datasets", headers={"X-API-Key": "wrong"}, files={"file": ("test.csv", b"A\n1", "text/csv")})
    assert res.status_code == 401
    settings.API_KEY = ""

def test_valid_api_key():
    settings.API_KEY = "test_key"
    res = client.post("/api/v1/datasets", headers={"X-API-Key": "test_key"}, files={"file": ("test.csv", b"A\n1", "text/csv")})
    if res.status_code != 200:
        print("FAILED WITH:", res.json())
    assert res.status_code == 200
    settings.API_KEY = ""

def test_upload_file_size_limit():
    settings.MAX_UPLOAD_SIZE_MB = 0 # 0MB limit
    res = client.post("/api/v1/datasets", files={"file": ("test.csv", b"A\n1", "text/csv")})
    assert res.status_code == 413
    assert "too large" in res.json()["error"]["message"].lower()
    settings.MAX_UPLOAD_SIZE_MB = 50

def test_upload_row_limit():
    settings.MAX_DATASET_ROWS = 1
    res = client.post("/api/v1/datasets", files={"file": ("test.csv", b"A\n1\n2\n", "text/csv")})
    assert res.status_code == 413
    assert "rows" in res.json()["error"]["message"].lower()
    settings.MAX_DATASET_ROWS = 100000
    
def test_prompt_length_limit():
    settings.MAX_PROMPT_LENGTH = 10
    res = client.post("/api/v1/chat", json={"dataset_id": "fake", "message": "This is way too long"})
    assert res.status_code == 413
    settings.MAX_PROMPT_LENGTH = 2000
