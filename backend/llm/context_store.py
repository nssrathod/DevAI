class ContextStore:
    """
    Lightweight in-memory store for one pipeline run.
    Each agent writes its output here under a clear key; downstream agents
    read only the keys they actually need, instead of receiving everything.

    This is deliberately simple for now — a dict wrapper, not a database.
    Later, this is the natural place to start writing into Neo4j instead:
    same interface (get/set by key), but backed by graph nodes.
    """
    def __init__(self):
        self._data = {}

    def set(self, key: str, value):
        self._data[key] = value

    def get(self, key: str):
        return self._data.get(key)

    def get_many(self, keys: list) -> dict:
        return {k: self._data.get(k) for k in keys}