import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app
from app.services.dataset_store import dataset_store
from app.services.conversation_store import conversation_store
from src.core.context import AppContext
import pandas as pd

client = TestClient(app)

@pytest.fixture
def test_dataset(db):
    df = pd.DataFrame({"A": [1, 2], "B": ["x", "y"]})
    ctx = AppContext(df)
    ds_id = dataset_store.add(ctx, db=db)
    db.commit()
    yield ds_id
    dataset_store._cache.clear()

@patch("src.agent.data_scientist.DataScientistAgent.run")
def test_conversation_api_lifecycle(mock_run, test_dataset):
    mock_run.return_value = {
        "status": "success",
        "answer": "Mocked Answer",
        "steps": 1,
        "tool_calls": [],
        "errors": [],
        "duration_sec": 1.0,
        "termination_reason": "final_answer"
    }

    # 1. First turn (no conv_id)
    resp1 = client.post("/api/v1/chat", json={
        "dataset_id": test_dataset,
        "message": "First message"
    })
    assert resp1.status_code == 200
    data1 = resp1.json()
    conv_id = data1["conversation_id"]
    assert conv_id is not None
    assert mock_run.call_args[1]["conversation_history"] == []
    
    # 2. Second turn (with conv_id)
    resp2 = client.post("/api/v1/chat", json={
        "dataset_id": test_dataset,
        "conversation_id": conv_id,
        "message": "Second message"
    })
    assert resp2.status_code == 200
    history_passed = mock_run.call_args[1]["conversation_history"]
    assert len(history_passed) == 2
    assert history_passed[0]["role"] == "user"
    assert history_passed[0]["content"] == "First message"
    assert history_passed[1]["role"] == "assistant"
    assert history_passed[1]["content"] == "Mocked Answer"
    
    # 3. Retrieve conversation
    resp3 = client.get(f"/api/v1/conversations/{conv_id}")
    assert resp3.status_code == 200
    data3 = resp3.json()
    assert data3["dataset_id"] == test_dataset
    assert data3["message_count"] == 4 # user, asst, user, asst
    
    # 4. Dataset mismatch
    resp_bad = client.post("/api/v1/chat", json={
        "dataset_id": "wrong_ds",
        "conversation_id": conv_id,
        "message": "Hello"
    })
    assert resp_bad.status_code == 404 # wrong ds
    
    # Add wrong ds to store
    wrong_ctx = AppContext(pd.DataFrame())
    # We must add to dataset store via the mock or via the actual db. 
    # But wait, we don't have db fixture inside test_conversation_api_lifecycle!
    # Let's just create a new dataset using the API directly!
    res_wrong = client.post("/api/v1/datasets", files={"file": ("wrong.csv", b"X\n1", "text/csv")})
    wrong_ds = res_wrong.json()["dataset_id"]
    
    resp_bad_2 = client.post("/api/v1/chat", json={
        "dataset_id": wrong_ds,
        "conversation_id": conv_id,
        "message": "Hello"
    })
    assert resp_bad_2.status_code == 400
    assert "does not match" in resp_bad_2.json()["error"]["message"]
    
    # 5. Delete conversation
    resp_del = client.delete(f"/api/v1/conversations/{conv_id}")
    assert resp_del.status_code == 200
    
    # 6. Retrieve after delete
    resp_after = client.get(f"/api/v1/conversations/{conv_id}")
    assert resp_after.status_code == 404
