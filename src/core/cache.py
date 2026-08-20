import json
from collections import OrderedDict
from typing import Any, Optional

class ToolResultCache:
    def __init__(self, max_entries: int = 100):
        self.max_entries = max_entries
        self._cache: OrderedDict = OrderedDict()

    def _generate_key(self, dataset_id: str, tool_name: str, arguments: dict) -> str:
        # Normalize arguments
        norm_args = json.dumps(arguments, sort_keys=True)
        return f"{dataset_id}::{tool_name}::{norm_args}"

    def get(self, dataset_id: str, tool_name: str, arguments: dict) -> Optional[Any]:
        key = self._generate_key(dataset_id, tool_name, arguments)
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        return None

    def set(self, dataset_id: str, tool_name: str, arguments: dict, value: Any):
        key = self._generate_key(dataset_id, tool_name, arguments)
        self._cache[key] = value
        self._cache.move_to_end(key)
        if len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)

    def contains(self, dataset_id: str, tool_name: str, arguments: dict) -> bool:
        key = self._generate_key(dataset_id, tool_name, arguments)
        return key in self._cache

    def clear(self):
        self._cache.clear()

tool_cache = ToolResultCache()
