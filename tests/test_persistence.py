import pytest
import os
from fastapi.testclient import TestClient
from app.main import app
from app.db.database import Base, engine, SessionLocal
from app.services.dataset_store import dataset_store
from app.services.conversation_store import conversation_store
from app.services.run_store import run_store

client = TestClient(app)

def test_dataset_persistence():
    # 1. Upload
    csv_content = b"A,B\n1,2\n3,4"
    resp = client.post("/api/v1/datasets", files={"file": ("test.csv", csv_content, "text/csv")})
    assert resp.status_code == 200
    ds_id = resp.json()["dataset_id"]
    
    # 2. Clear in-memory cache to simulate restart
    dataset_store._cache.clear()
    
    # 3. Retrieve
    resp2 = client.get(f"/api/v1/datasets/{ds_id}")
    assert resp2.status_code == 200
    assert resp2.json()["rows"] == 2
    
def test_conversation_persistence(db):
    csv_content = b"A,B\n1,2\n3,4"
    resp = client.post("/api/v1/datasets", files={"file": ("test.csv", csv_content, "text/csv")})
    ds_id = resp.json()["dataset_id"]
    
    conv_id = conversation_store.create(ds_id, db=db)
    db.commit()
    conversation_store.add_message(conv_id, "user", "Hello", db=db)
    db.commit()
    
    # Retrieve directly
    resp_conv = client.get(f"/api/v1/conversations/{conv_id}")
    assert resp_conv.status_code == 200
    assert resp_conv.json()["message_count"] == 1
    
    # Try with wrong ds_id via chat endpoint
    resp_chat = client.post("/api/v1/chat", json={"dataset_id": "wrong_ds", "conversation_id": conv_id, "message": "Test"})
    assert resp_chat.status_code == 404 # Dataset not found is raised first
    
def test_run_persistence(db):
    csv_content = b"A,B\n1,2\n3,4"
    resp = client.post("/api/v1/datasets", files={"file": ("test.csv", csv_content, "text/csv")})
    ds_id = resp.json()["dataset_id"]
    
    conv_id = conversation_store.create(ds_id, db=db)
    db.commit()
    
    run_id = run_store.create_run(conv_id, ds_id, "What is A?", db=db)
    db.commit()
    
    run_data = client.get(f"/api/v1/runs/{run_id}").json()
    assert run_data["run_id"] == run_id
    assert run_data["status"] == "queued"
    
def test_cleanup():
    from app.services.cleanup import run_cleanup
    res = run_cleanup()
    assert isinstance(res["runs_deleted"], int)
