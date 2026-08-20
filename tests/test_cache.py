import pytest
from src.core.cache import tool_cache

def test_tool_cache_lifecycle():
    tool_cache.clear()
    
    # Set
    tool_cache.set("ds_1", "tool_A", {"a": 1, "b": 2}, {"result": "success"})
    
    # Get Hit
    res = tool_cache.get("ds_1", "tool_A", {"b": 2, "a": 1}) # Order shouldn't matter
    assert res == {"result": "success"}
    
    # Get Miss (wrong ds)
    assert tool_cache.get("ds_2", "tool_A", {"a": 1, "b": 2}) is None
    
    # Get Miss (wrong tool)
    assert tool_cache.get("ds_1", "tool_B", {"a": 1, "b": 2}) is None
    
    # Get Miss (wrong args)
    assert tool_cache.get("ds_1", "tool_A", {"a": 2, "b": 2}) is None
    
    # LRU eviction
    for i in range(105):
        tool_cache.set("ds_1", "tool_X", {"i": i}, i)
        
    assert tool_cache.get("ds_1", "tool_A", {"a": 1, "b": 2}) is None # Evicted
    assert tool_cache.get("ds_1", "tool_X", {"i": 100}) == 100 # Still there
