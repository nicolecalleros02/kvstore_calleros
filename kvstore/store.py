from kvstore.hashtable import HashTable
from kvstore.responses import NIL, OK


class Store:
    """Holds the key-value data and implements each command."""

    def __init__(self) -> None:
        # Own hash table, not a built-in dict.
        self.data = HashTable()

    def set(self, key: str, value: str) -> str:
        """Store a value. put() replaces any old value (last write wins)."""
        self.data.put(key, value)
        return OK

    def get(self, key: str) -> str:
        """Return the value for key, or NIL if it doesn't exist."""
        if not self.data.contains(key):
            return NIL
        return self.data.get(key)

    def delete(self, key: str) -> int:
        """Remove a key. Return 1 if it existed, else 0."""
        return int(self.data.delete(key))

    def exists(self, key: str) -> int:
        """Return 1 if the key exists, else 0."""
        return int(self.data.contains(key))
