import pytest
from app.services.conversation_store import ConversationStore
from app.core.config import settings

def test_conversation_store_lifecycle(db):
    store = ConversationStore()
    
    # We must have a dataset to satisfy the foreign key constraint
    from app.services.dataset_store import dataset_store
    from src.core.context import AppContext
    import pandas as pd
    dataset_id = dataset_store.add(AppContext(pd.DataFrame({"A": [1]})), db=db)
    
    # Create
    conv_id = store.create(dataset_id, db=db)
    assert conv_id.startswith("conv_")
    
    # Retrieve
    conv = store.get(conv_id, db=db)
    assert conv["dataset_id"] == dataset_id
    assert len(conv["messages"]) == 0
    
    # Add message
    store.add_message(conv_id, "user", "Hello", db=db)
    conv = store.get(conv_id, db=db)
    assert len(conv["messages"]) == 1
    assert conv["messages"][0]["role"] == "user"
    assert conv["messages"][0]["content"] == "Hello"
    
    # Bounded history
    for i in range(settings.MAX_CONVERSATION_MESSAGES + 5):
        store.add_message(conv_id, "user", f"msg_{i}", db=db)
        
    conv = store.get(conv_id, db=db)
    assert len(conv["messages"]) == settings.MAX_CONVERSATION_MESSAGES
    assert conv["messages"][-1]["content"] == f"msg_{settings.MAX_CONVERSATION_MESSAGES + 4}"
    
    # Delete
    assert store.delete(conv_id, db=db) is True
    assert store.get(conv_id, db=db) is None
    assert store.delete("non_existent", db=db) is False
