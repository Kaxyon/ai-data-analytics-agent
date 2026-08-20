import pytest
from unittest.mock import patch

from app.services.agent_runner import execute_agent_run
from app.services.run_store import run_store
from app.services.dataset_store import dataset_store
from app.services.conversation_store import conversation_store
from src.core.context import AppContext
from app.schemas.runs import RunStatus
import pandas as pd

@pytest.fixture
def mock_stores(db):
    dataset_store._cache.clear()
    
    ctx = AppContext(pd.DataFrame())
    ds_id = dataset_store.add(ctx, db=db)
    db.commit()
    conv_id = conversation_store.create(ds_id, db=db)
    db.commit()
    conversation_store.add_message(conv_id, "user", "Question 1", db=db)
    db.commit()
    
    run_id = run_store.create_run(conv_id, ds_id, "Question 1", db=db)
    db.commit()
    return ds_id, conv_id, run_id

@patch("src.agent.data_scientist.DataScientistAgent.run")
def test_execute_agent_run_success(mock_run, mock_stores, db):
    ds_id, conv_id, run_id = mock_stores
    
    mock_run.return_value = {
        "status": "success",
        "answer": "Answer 1",
        "steps": 2,
        "tool_calls": [],
        "duration_sec": 1.5,
        "termination_reason": "final_answer"
    }
    
    execute_agent_run(run_id)
    
    # Verify run store updated
    run = run_store.get_run(run_id, db=db)
    assert run["status"] == RunStatus.COMPLETED.value
    assert run["answer"] == "Answer 1"
    assert run["steps"] == 2
    
    # Verify active run cleared
    assert not run_store.has_active_run(conv_id, db=db)
    
    # Verify conversation store updated
    conv = conversation_store.get(conv_id, db=db)
    assert len(conv["messages"]) == 2
    assert conv["messages"][1]["role"] == "assistant"
    assert conv["messages"][1]["content"] == "Answer 1"

@patch("src.agent.data_scientist.DataScientistAgent.run")
def test_execute_agent_run_exception(mock_run, mock_stores, db):
    ds_id, conv_id, run_id = mock_stores
    
    mock_run.side_effect = Exception("Crashed")
    
    execute_agent_run(run_id)
    
    run = run_store.get_run(run_id, db=db)
    assert run["status"] == RunStatus.FAILED.value
    assert run["error"]["type"] == "SystemError"
    
    # Verify active run cleared
    assert not run_store.has_active_run(conv_id, db=db)
    
    # Verify conversation store NOT updated with assistant message
    conv = conversation_store.get(conv_id, db=db)
    assert len(conv["messages"]) == 1 # Only the user message
