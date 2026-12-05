"""Store: the command logic. No printing or parsing happens here."""

import math
import time
from collections.abc import Callable
from typing import Any

from kvstore.hashtable import HashTable
from kvstore.responses import NIL, OK


def merge_sort(items: list[str]) -> list[str]:
    """Return a new list sorted in lexicographic order (our own sort)."""
    if len(items) <= 1:
        return items
    # Split the list into two halves, recursively sort each half, and then merge the sorted halves back together.
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    merged: list[str] = []
    i = j = 0
    # Merge the two sorted halves into a single sorted list. Compare the elements from the left and right halves, and append the smaller element to the merged list. Continue this process until all elements from both halves have been added to the merged list. Finally, return the merged list as the result of the merge sort.
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    # Append any remaining elements from the left and right halves to the merged list. This ensures that all elements are included in the final sorted list, even if one half has more elements than the other. The merged list is then returned as the final result of the merge sort algorithm.
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


class Store:
    """Holds the key-value data and implements each command.

    A value in self.data is a str, a HashTable (hash), or a list.
    """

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

    def _typed(self, key: str, kind: type) -> Any:
        """Return the value if it exists and has the right type, else None.

        Raises TypeError if the key exists but holds a different type.
        """
        self._purge(key)
        if not self.data.contains(key):
            return None
        value = self.data.get(key)
        if not isinstance(value, kind):
            raise TypeError
        return value

    def set(self, key: str, value: str) -> str:
        """Store a value. put() replaces any old value (last write wins)."""
        self.data.put(key, value)
        self.expires.delete(key)  # a fresh SET clears any expiry
        return OK

    def get(self, key: str) -> str:
        """Return the value for key, or NIL. Raises TypeError if not a string."""
        value = self._typed(key, str)
        # If the value is None, it means that the key does not exist or has expired, so we return NIL. Otherwise, we return the actual value associated with the key.
        if value is None:
            return NIL
        return value

    def delete(self, key: str) -> int:
        """Remove a key of any type. Return 1 if it existed, else 0."""
        self._purge(key)
        self.expires.delete(key)
        return int(self.data.delete(key))

    def exists(self, key: str) -> int:
        """Return 1 if the key exists (any type), else 0."""
        self._purge(key)
        return int(self.data.contains(key))

    def mset(self, pairs: list[str]) -> str:
        """Set several key-value pairs. pairs is [k1, v1, k2, v2, ...]."""
        for i in range(0, len(pairs), 2):
            self.data.put(pairs[i], pairs[i + 1])
            self.expires.delete(pairs[i])
        return OK

    def mget(self, keys: list[str]) -> list[str]:
        """Return each key's value, or NIL for missing or non-string keys."""
        results = []
        for key in keys:
            try:
                results.append(self.get(key))
            except TypeError:
                results.append(NIL)
        return results

    def incr(self, key: str) -> int:
        """Add 1 to a numeric value (a missing key counts as 0)."""
        return self._add(key, 1)

    def decr(self, key: str) -> int:
        """Subtract 1 from a numeric value (a missing key counts as 0)."""
        return self._add(key, -1)

    def _add(self, key: str, delta: int) -> int:
        """Shared logic for INCR/DECR.

        Raises ValueError if not an integer, TypeError if not a string.
        """
        raw = self._typed(key, str)
        # int() raises ValueError for non-integers; nothing is written then.
        current = 0 if raw is None else int(raw)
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
        # Return 1 to indicate that the expiry was successfully set for the existing key. If the key does not exist, return 0 to indicate that the expiry could not be set.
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

    def hset(self, name: str, field: str, value: str) -> int:
        """Set a hash field. Return 1 if the field is new, 0 if replaced."""
        table = self._typed(name, HashTable)
        # If the hash does not exist, create a new HashTable and store it in self.data under the given name. Then, check if the field already exists in the hash table. If it does, replace its value with the new value. If it does not exist, add the new field-value pair to the hash table. Finally, return 1 if the field was newly added, or 0 if it was replaced.
        if table is None:
            table = HashTable()
            self.data.put(name, table)
        is_new = not table.contains(field)
        table.put(field, value)
        return int(is_new)

    def hget(self, name: str, field: str) -> str:
        """Return a hash field's value, or NIL if the hash or field is missing."""
        table = self._typed(name, HashTable)
        if table is None or not table.contains(field):
            return NIL
        return table.get(field)

    def hgetall(self, name: str) -> list[str]:
        """Return 'field value' lines for a hash, sorted by field."""
        table = self._typed(name, HashTable)
        if table is None:
            return []
        return [f"{field} {table.get(field)}" for field in merge_sort(table.keys())]

    def push(self, key: str, value: str, left: bool) -> int:
        """Add to the front (left) or back of a list. Return the new length."""
        items = self._typed(key, list)
        if items is None:
            items = []
            self.data.put(key, items)
        if left:
            items.insert(0, value)
        else:
            items.append(value)
        return len(items)

    def pop(self, key: str, left: bool) -> str:
        """Remove and return the first (left) or last item, or NIL if empty."""
        items = self._typed(key, list)
        if not items:
            return NIL
        return items.pop(0) if left else items.pop()

    def lrange(self, key: str, start: int, stop: int) -> list[str]:
        """Return list items from start to stop, inclusive. Negatives count back."""
        items = self._typed(key, list)
        if items is None:
            return []
        n = len(items)
        # Adjust start and stop indices to handle negative values and ensure they are within bounds. If start is greater than stop after adjustment, return an empty list. Otherwise, return the sublist of items from start to stop (inclusive).
        if start < 0:
            start += n
        if stop < 0:
            stop += n
        # Ensure start and stop are within the valid range of indices for the list. If start is less than 0, set it to 0. If stop is greater than or equal to n, set it to n - 1. This ensures that the returned sublist will not exceed the bounds of the original list.
        start = max(start, 0)
        stop = min(stop, n - 1)
        if start > stop:
            return []
        return items[start : stop + 1]

    def range_keys(self, start: str, end: str | None) -> list[str]:
        """Return string-valued keys with start <= key <= end, sorted.

        end=None means no upper bound.
        """
        matches = []
        for key in self.data.keys():  # keys() returns a copy, so purging is safe
            self._purge(key)
            if not self.data.contains(key):
                continue  # it just expired
            if not isinstance(self.data.get(key), str):
                continue  # skip hashes and lists
            if key >= start and (end is None or key <= end):
                matches.append(key)
        return merge_sort(matches)
