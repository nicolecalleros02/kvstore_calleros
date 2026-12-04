import math
import time
from collections.abc import Callable

from kvstore.hashtable import HashTable
from kvstore.responses import NIL, OK


class Store:
    """Holds the key-value data and implements each command."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        # Own hash table, not a built-in dict.
        self.data = HashTable()
        # key -> absolute deadline (Unix timestamp). Also our own HashTable.
        self.expires = HashTable()
        # Injectable so tests can fake the time instead of sleeping.
        self.clock = clock

    def _purge(self, key: str) -> None:
        """Lazily remove key if its deadline has passed."""
        deadline = self.expires.get(key)
        if deadline is not None and deadline <= self.clock():
            self.data.delete(key)
            self.expires.delete(key)

    def set(self, key: str, value: str) -> str:
        """Store a value. put() replaces any old value (last write wins)."""
        self.data.put(key, value)
        self.expires.delete(key)  # a fresh SET clears any expiry
        return OK

    def get(self, key: str) -> str:
        """Return the value for key, or NIL if it doesn't exist."""
        self._purge(key)
        if not self.data.contains(key):
            return NIL
        return self.data.get(key)

    def delete(self, key: str) -> int:
        """Remove a key. Return 1 if it existed, else 0."""
        self._purge(key)
        self.expires.delete(key)
        return int(self.data.delete(key))

    def exists(self, key: str) -> int:
        """Return 1 if the key exists, else 0."""
        self._purge(key)
        return int(self.data.contains(key))

    def mset(self, pairs: list[str]) -> str:
        """Set several key-value pairs. pairs is [k1, v1, k2, v2, ...]."""
        for i in range(0, len(pairs), 2):
            self.data.put(pairs[i], pairs[i + 1])
            self.expires.delete(pairs[i])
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
        self._purge(key)
        if self.data.contains(key):
            # int() raises ValueError for non-integers; nothing is written then.
            current = int(self.data.get(key))
        else:
            current = 0
        new_value = current + delta
        # put() keeps any existing expiry, since we don't touch self.expires.
        self.data.put(key, str(new_value))
        return new_value

    def flushdb(self) -> str:
        """Delete every key and every expiry."""
        self.data.clear()
        self.expires.clear()
        return OK

    def expire_at(self, key: str, deadline: float) -> int:
        """Set an absolute expiry time. Return 1 if the key exists, else 0."""
        self._purge(key)
        if not self.data.contains(key):
            return 0
        self.expires.put(key, deadline)
        self._purge(key)
        return 1

    def ttl(self, key: str) -> int:
        """Remaining whole seconds, -1 if no expiry, -2 if the key is missing."""
        self._purge(key)
        if not self.data.contains(key):
            return -2
        deadline = self.expires.get(key)
        if deadline is None:
            return -1
        return math.ceil(deadline - self.clock())
