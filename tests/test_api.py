import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
import io
import pandas as pd

from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_dataset_upload_invalid():
    response = client.post("/api/v1/datasets", files={"file": ("test.txt", b"a,b\n1,2", "text/plain")})
    assert response.status_code == 400
    assert "Only CSV files" in response.json()["error"]["message"]

def test_dataset_upload_empty():
    response = client.post("/api/v1/datasets", files={"file": ("test.csv", b"", "text/csv")})
    assert response.status_code == 400
    assert "empty" in response.json()["error"]["message"]

@patch("src.agent.data_scientist.chat_with_tools")
def test_full_integration(mock_chat):
    from tests.test_agent import MockMessage
    mock_chat.return_value = MockMessage(content="Here is the final answer.")

    # 1. Upload dataset
    csv_content = b"A,B\n1,x\n2,y\n"
    res1 = client.post("/api/v1/datasets", files={"file": ("test.csv", csv_content, "text/csv")})
    assert res1.status_code == 200
    data = res1.json()
    assert "dataset_id" in data
    assert data["rows"] == 2
    
    dataset_id = data["dataset_id"]
    
    # 2. Get dataset metadata
    res2 = client.get(f"/api/v1/datasets/{dataset_id}")
    assert res2.status_code == 200
    assert res2.json()["rows"] == 2
    
    # 3. Get preview
    res3 = client.get(f"/api/v1/datasets/{dataset_id}/preview?limit=1")
    assert res3.status_code == 200
    assert res3.json()["rows_returned"] == 1
    
    # 4. Chat request
    res4 = client.post("/api/v1/chat", json={"dataset_id": dataset_id, "message": "Test message"})
    assert res4.status_code == 200
    chat_data = res4.json()
    assert chat_data["status"] == "queued"
    assert "run_id" in chat_data
    
    run_id = chat_data["run_id"]
    
    # 5. Get run
    res5 = client.get(f"/api/v1/runs/{run_id}")
    assert res5.status_code == 200
    run_data = res5.json()
    assert run_data["run_id"] == run_id
    assert run_data["dataset_id"] == dataset_id
    assert run_data["question"] == "Test message"
    assert run_data["status"] == "completed"
    assert run_data["answer"] == "Here is the final answer."

def test_dataset_not_found():
    res = client.get("/api/v1/datasets/fake_id")
    assert res.status_code == 404
    
def test_chat_dataset_not_found():
    res = client.post("/api/v1/chat", json={"dataset_id": "fake_id", "message": "hello"})
    assert res.status_code == 404
