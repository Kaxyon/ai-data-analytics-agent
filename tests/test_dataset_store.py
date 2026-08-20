import pytest
import pandas as pd
from app.services.dataset_store import DatasetStore
from src.core.context import AppContext

def test_dataset_store_add_get(db):
    store = DatasetStore()
    df = pd.DataFrame({"A": [1, 2]})
    ctx = AppContext(df)
    
    did = store.add(ctx, db=db)
    assert did is not None
    assert store.exists(did, db=db)
    
    retrieved = store.get(did, db=db)
    assert retrieved is not None
    assert retrieved.dataset_id == did

def test_dataset_store_delete(db):
    store = DatasetStore()
    df = pd.DataFrame({"A": [1, 2]})
    ctx = AppContext(df)
    did = store.add(ctx, db=db)
    
    assert store.exists(did, db=db)
    assert store.delete(did, db=db)
    assert not store.exists(did, db=db)
    assert not store.delete(did, db=db)

def test_dataset_store_missing(db):
    store = DatasetStore()
    assert store.get("fake", db=db) is None
    assert not store.exists("fake", db=db)
