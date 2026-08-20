import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app
from app.services.dataset_store import dataset_store
from app.services.conversation_store import conversation_store
from app.services.run_store import run_store
from src.core.context import AppContext
import pandas as pd

client = TestClient(app)

@pytest.fixture
def mock_stores(db):
    dataset_store._cache.clear()
    
    ctx = AppContext(pd.DataFrame())
    ds_id = dataset_store.add(ctx, db=db)
    db.commit()
    return ds_id

@patch("app.api.chat.BackgroundTasks.add_task")
def test_async_chat_endpoint(mock_add_task, mock_stores):
    ds_id = mock_stores
    
    # Send chat request
    resp = client.post("/api/v1/chat", json={
        "dataset_id": ds_id,
        "message": "Hello"
    })
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "queued"
    
    run_id = data["run_id"]
    conv_id = data["conversation_id"]
    
    # Verify task was scheduled
    mock_add_task.assert_called_once()
    assert run_id is not None
    
    # Verify run is retrievable
    run_resp = client.get(f"/api/v1/runs/{run_id}")
    assert run_resp.status_code == 200
    assert run_resp.json()["status"] == "queued"
    
    # Verify conflict prevention
    resp2 = client.post("/api/v1/chat", json={
        "dataset_id": ds_id,
        "conversation_id": conv_id,
        "message": "Concurrent message"
    })
    assert resp2.status_code == 409
    assert "active run" in resp2.json()["error"]["message"].lower()
