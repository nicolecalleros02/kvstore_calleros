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

    def mset(self, pairs: list[str]) -> str:
        """Set several key-value pairs. pairs is [k1, v1, k2, v2, ...]."""
        for i in range(0, len(pairs), 2):
            self.data.put(pairs[i], pairs[i + 1])
        return OK

    def mget(self, keys: list[str]) -> list[str]:
        """Return each key's value, or NIL for missing keys, in order."""
        return [self.get(key) for key in keys]

    def incr(self, key: str) -> int:
        """Add 1 to a numeric value (a missing key counts as 0)."""
        return self._add(key, 1)

    def decr(self, key: str) -> int:
        """Subtract 1 from a numeric value (a missing key counts as 0)."""
        return self._add(key, -1)

    def _add(self, key: str, delta: int) -> int:
        """Shared logic for INCR/DECR. Raises ValueError if not an integer."""
        if self.data.contains(key):
            current = int(self.data.get(key))  # ValueError propagates, nothing written
        else:
            current = 0
        new_value = current + delta
        self.data.put(key, str(new_value))
        return new_value

    def flushdb(self) -> str:
        """Delete every key."""
        self.data.clear()
        return OK
