"""A hash table with separate chaining. No built-in dict or set allowed."""

from typing import Any

MAX_LOAD_FACTOR = 0.75


class HashTable:
    """Maps string keys to values using buckets of (key, value) pairs."""

    def __init__(self, initial_buckets: int = 8) -> None:
        # Each bucket is a list; [[] for ...] makes a separate list per bucket.
        self.buckets: list[list[tuple[str, Any]]] = [[] for _ in range(initial_buckets)]
        self.size = 0

    def _hash(self, key: str) -> int:
        """32-bit FNV-1a hash (stable across runs, unlike built-in hash())."""
        h = 2166136261
        # FNV-1a: xor each byte, then multiply by prime
        for c in key:
            h ^= ord(c)
            h = (h * 16777619) & 0xFFFFFFFF
        return h

    def _index(self, key: str) -> int:
        """Bucket index for a key given the current bucket count."""
        return self._hash(key) % len(self.buckets)

    def put(self, key: str, value: Any) -> None:
        """Insert or replace a key. Resize if load factor exceeds 0.75."""
        bucket = self.buckets[self._index(key)]
        # If the key already exists, replace its value. Otherwise, append a new (key, value) pair.
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)  # replace: last write wins
                return
        bucket.append((key, value))
        self.size += 1
        # Resize if the load factor exceeds the maximum allowed.
        if self.size / len(self.buckets) > MAX_LOAD_FACTOR:
            self._resize()

    def get(self, key: str) -> Any:
        """Return the value for key, or None if missing."""
        for k, v in self.buckets[self._index(key)]:
            # If the key matches, return the corresponding value. Otherwise, return None to indicate the key is missing.
            if k == key:
                return v
        return None

    def delete(self, key: str) -> bool:
        """Remove key. Return True if it existed."""
        bucket = self.buckets[self._index(key)]
        for i, (k, _) in enumerate(bucket):
            # If the key matches, delete the (key, value) pair from the bucket, decrement the size, and return True to indicate that the key existed. Otherwise, return False to indicate that the key was not found.
            if k == key:
                del bucket[i]
                self.size -= 1
                return True
        return False

    def contains(self, key: str) -> bool:
        """Check existence separately from get(), so stored None stays unambiguous."""
        for k, _ in self.buckets[self._index(key)]:
            # If the key matches, return True to indicate that the key exists in the hash table. Otherwise, return False to indicate that the key is not present.
            if k == key:
                return True
        return False

    def keys(self) -> list[str]:
        """Return every key (in no particular order)."""
        return [k for bucket in self.buckets for k, _ in bucket]

    def clear(self) -> None:
        """Remove everything, keeping the current bucket count."""
        self.buckets = [[] for _ in range(len(self.buckets))]
        self.size = 0

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return self.size

    def _resize(self) -> None:
        """Double the bucket count and rehash every pair."""
        new_buckets: list[list[tuple[str, Any]]] = [
            [] for _ in range(len(self.buckets) * 2)
        ]
        # Rehash every (key, value) pair into the new buckets. The index for each key must be recomputed because it depends on the new bucket count.
        for bucket in self.buckets:
            for k, v in bucket:
                # Index must be recomputed: it depends on the bucket count.
                new_buckets[self._hash(k) % len(new_buckets)].append((k, v))
        self.buckets = new_buckets
